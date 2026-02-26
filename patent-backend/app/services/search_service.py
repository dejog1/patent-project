import time
from typing import List, Dict, Any
from app.integrations.uspto_client import search_by_phrase, search_by_concept_group, search_by_cpc
from app.services.ai_service import extract_search_keywords, analyze_similarity
from app.schemas.patent import SearchResponse, SimilarPatent


def run_patent_search(description: str) -> SearchResponse:
    """
    Three-layer search strategy:

    Layer 1 — Phrase search: short 2-3 word keywords that actually appear in patents.
               High precision, may miss some patents.

    Layer 2 — Concept group search: all terms must appear together (AND logic).
               Finds patents that discuss all aspects of the invention even if
               the exact phrase isn't there. Best for finding relevant patents.

    Layer 3 — CPC classification: finds patents in the same technical category.
               Good for catching patents that use different terminology.
    """

    # Step 1: AI generates short keywords + concept groups + CPC classes
    keywords_data = extract_search_keywords(description)
    keywords: List[str] = keywords_data.get("keywords", [])
    concept_groups: List[List[str]] = keywords_data.get("concept_groups", [])
    cpc_classes: List[str] = keywords_data.get("cpc_classes", [])
    search_summary: str = keywords_data.get("search_summary", "")

    print(f"Keywords (short): {keywords}")
    print(f"Concept groups: {concept_groups}")
    print(f"CPC classes: {cpc_classes}")

    all_patents: List[Dict[str, Any]] = []

    # Layer 1: Exact phrase search for each short keyword
    for kw in keywords:
        if len(kw.split()) >= 2:  # only phrases, not single words
            found = search_by_phrase(kw, max_results=100)
            if found:
                print(f"  Phrase '{kw}': {len(found)} patents")
            all_patents.extend(found)
            time.sleep(0.2)

    print(f"After layer 1 (phrase): {len(all_patents)} patents")

    # Layer 2: Concept group AND search — most powerful layer
    for group in concept_groups:
        if len(group) >= 2:
            found = search_by_concept_group(group, max_results=100)
            if found:
                print(f"  Concept {group}: {len(found)} patents")
            all_patents.extend(found)
            time.sleep(0.2)

    print(f"After layer 2 (concept groups): {len(all_patents)} patents")

    # Layer 3: CPC classification search
    for cpc in cpc_classes[:4]:
        found = search_by_cpc(cpc.strip(), max_results=100)
        if found:
            print(f"  CPC '{cpc}': {len(found)} patents")
        all_patents.extend(found)
        time.sleep(0.3)

    print(f"After layer 3 (CPC): {len(all_patents)} patents")

    # Deduplicate by patent_id
    seen: set = set()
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
            message="No patents found in the USPTO database matching your idea."
        )

    # Step 4: AI similarity analysis on top candidates
    ai_results = analyze_similarity(description, unique_patents)
    print(f"Patents with >= 70% similarity: {len(ai_results)}")

    # Step 5: Map to response schema
    similar_patents: List[SimilarPatent] = []
    for r in ai_results:
        original = r.get("original", {})
        pid = original.get("patent_id", "")
        assignees = original.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization", "") if assignees else None

        similar_patents.append(SimilarPatent(
            patent_number=pid,
            title=original.get("patent_title", "N/A"),
            abstract=(original.get("patent_abstract", "") or "")[:600],
            assignee=assignee,
            publication_date=original.get("patent_date"),
            similarity_percent=r.get("similarity_percent", 0),
            similarity_level="HIGH",
            explanation=r.get("explanation", ""),
            overlapping_features=r.get("overlapping_features", []),
            differences=r.get("differences", []),
            uspto_link=f"https://ppubs.uspto.gov/pubwebapp/external.html?q=({pid}).pn."
        ))

    if not similar_patents:
        message = (
            f"Searched {total_found} USPTO patents. "
            "No patents found with ≥70% similarity to your idea. "
            "Your idea may be novel — consult a patent attorney to confirm."
        )
    else:
        message = (
            f"Found {len(similar_patents)} patent(s) with ≥70% similarity "
            f"out of {total_found} searched. "
            "Consult a patent attorney before proceeding."
        )

    return SearchResponse(
        description=description,
        keywords=keywords,
        cpc_classes=cpc_classes,
        search_summary=search_summary,
        total_found=total_found,
        similar_patents=similar_patents,
        has_high_similarity=len(similar_patents) > 0,
        message=message
    )