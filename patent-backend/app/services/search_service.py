import time
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.integrations.uspto_client import search_by_phrase, search_by_concept_group, search_by_cpc
from app.integrations.epo_client import search_epo
from app.services.ai_service import extract_search_keywords, analyze_similarity
from app.schemas.patent import SearchResponse, SimilarPatent

MAX_WORKERS = 5

def search_phrase_safe(kw: str) -> List[Dict[str, Any]]:
    try:
        return search_by_phrase(kw, max_results=100)
    except Exception as e:
        print(f"WARN Phrase search failed for {kw}: {e}")
        return []

def search_concept_safe(group: List[str]) -> List[Dict[str, Any]]:
    try:
        return search_by_concept_group(group, max_results=100)
    except Exception as e:
        print(f"WARN Concept search failed for {group}: {e}")
        return []

def search_cpc_safe(cpc: str) -> List[Dict[str, Any]]:
    try:
        return search_by_cpc(cpc.strip(), max_results=100)
    except Exception as e:
        print(f"WARN CPC search failed for {cpc}: {e}")
        return []

def run_patent_search(description: str, search_source: str = "both") -> SearchResponse:
    keywords_data = extract_search_keywords(description)
    keywords: List[str] = keywords_data.get("keywords", [])
    concept_groups: List[List[str]] = keywords_data.get("concept_groups", [])
    cpc_classes: List[str] = keywords_data.get("cpc_classes", [])
    search_summary: str = keywords_data.get("search_summary", "")

    print(f"Keywords: {keywords}")
    print(f"Concept groups: {concept_groups}")
    print(f"CPC classes: {cpc_classes}")
    print(f"Search source: {search_source}")

    all_patents: List[Dict[str, Any]] = []

    if search_source in ("uspto", "both"):
        # FIX: pretražuj SVE keywordove, ne samo multiword
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {executor.submit(search_phrase_safe, kw): kw for kw in keywords}
            for future in as_completed(futures):
                found = future.result()
                all_patents.extend(found)
        print(f"After USPTO layer 1 (phrase, all keywords): {len(all_patents)} patents")

        valid_groups = [g for g in concept_groups if len(g) >= 2]
        if valid_groups:
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {executor.submit(search_concept_safe, g): g for g in valid_groups}
                for future in as_completed(futures):
                    found = future.result()
                    all_patents.extend(found)
        print(f"After USPTO layer 2 (concept groups): {len(all_patents)} patents")

        if cpc_classes[:4]:
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {executor.submit(search_cpc_safe, cpc): cpc for cpc in cpc_classes[:4]}
                for future in as_completed(futures):
                    found = future.result()
                    all_patents.extend(found)
        print(f"After USPTO layer 3 (CPC): {len(all_patents)} patents")

    if search_source in ("epo", "both"):
        # FIX: povećaj max_results, dodaj debug log
        print(f"EPO: starting search with {len(keywords)} keywords...")
        try:
            epo_results = search_epo(
            keywords, 
            concept_groups, 
            max_results=200,
            cpc_filter="H01R"   # samo electrical connectors
            # ili "H04L" za data communication protocols
            # ili "H04L OR H01R" za oboje
        )

            print(f"EPO results: {len(epo_results)} patents")
            all_patents.extend(epo_results)
        except Exception as e:
            print(f"EPO search error: {type(e).__name__}: {e}")

    # Deduplicate
    seen = set()
    unique_patents: List[Dict[str, Any]] = []
    for p in all_patents:
        pid = p.get("patent_id") or p.get("patent_title", "")
        if pid and pid not in seen:
            seen.add(pid)
            unique_patents.append(p)

    total_found = len(unique_patents)
    print(f"Total unique patents: {total_found}")

    if not unique_patents:
        return SearchResponse(
            description=description,
            keywords=keywords,
            cpc_classes=cpc_classes,
            search_summary=search_summary,
            total_found=0,
            similar_patents=[],
            has_high_similarity=False,
            message="No patents found matching your idea.",
            source=search_source,
        )

    # FIX: šalji top 80 po keyword score, ne prvih 40 po datumu
    def quick_score(p: Dict[str, Any]) -> int:
        text = f"{p.get('patent_title', '')} {p.get('patent_abstract', '')}".lower()
        return sum(1 for kw in keywords if kw.lower() in text)

    unique_patents.sort(key=quick_score, reverse=True)
    ai_results = analyze_similarity(description, unique_patents[:80])
    print(f"Patents with ≥70% similarity: {len(ai_results)}")

    similar_patents: List[SimilarPatent] = []
    for r in ai_results:
        original = r.get("original", {})
        pid = original.get("patent_id", "")
        assignees = original.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization") if assignees else None
        source = original.get("source", "USPTO")

        if source == "EPO":
            link = f"https://worldwide.espacenet.com/patent/search?q=pn%3D{pid}"
        else:
            link = f"https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/{pid}"

        similar_patents.append(SimilarPatent(
            patent_number=pid,
            title=original.get("patent_title", "N/A"),
            abstract=(original.get("patent_abstract") or "")[:600],
            assignee=assignee,
            publication_date=original.get("patent_date"),
            similarity_percent=r.get("similarity_percent", 0),
            similarity_level="HIGH",
            explanation=r.get("explanation", ""),
            overlapping_features=r.get("overlapping_features", []),
            differences=r.get("differences", []),
            uspto_link=link,
            source=source,
        ))

    if not similar_patents:
        message = (f"Searched {total_found} patents ({search_source.upper()}). "
                   "No patents found with ≥70% similarity to your idea. "
                   "Your idea may be novel — consult a patent attorney to confirm.")
    else:
        message = (f"Found {len(similar_patents)} patents with ≥70% similarity "
                   f"out of {total_found} searched ({search_source.upper()}). "
                   "Consult a patent attorney before proceeding.")

    return SearchResponse(
        description=description,
        keywords=keywords,
        cpc_classes=cpc_classes,
        search_summary=search_summary,
        total_found=total_found,
        similar_patents=similar_patents,
        has_high_similarity=len(similar_patents) > 0,
        message=message,
        source=search_source,
    )
