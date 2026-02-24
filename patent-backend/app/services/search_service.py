import time
from typing import List, Dict, Any
from app.integrations.uspto_client import search_by_keywords, search_by_cpc
from app.services.ai_service import extract_search_keywords, analyze_similarity
from app.schemas.patent import SearchResponse, SimilarPatent


def run_patent_search(description: str) -> SearchResponse:
    # Korak 1: AI ekstrakcija pojmova
    keywords_data = extract_search_keywords(description)
    keywords: List[str] = keywords_data.get("keywords", [])
    cpc_classes: List[str] = keywords_data.get("cpc_classes", [])
    search_summary: str = keywords_data.get("search_summary", "")

    # Korak 2: USPTO pretraga
    all_patents: List[Dict[str, Any]] = []

    if keywords:
        kw_results = search_by_keywords(keywords, max_results=25)
        print(f"Keyword pretraga: {len(kw_results)} patenata")
        all_patents.extend(kw_results)

    for cpc in cpc_classes[:2]:
        cpc_prefix = cpc.replace(" ", "").split("/")[0]
        cpc_results = search_by_cpc(cpc_prefix, max_results=10)
        print(f"CPC pretraga ({cpc_prefix}): {len(cpc_results)} patenata")
        all_patents.extend(cpc_results)
        time.sleep(0.3)

    # Deduplikacija po patent_id
    seen = set()
    unique_patents: List[Dict[str, Any]] = []
    for p in all_patents:
        # PatentsView v1 koristi patent_id, ne patent_number
        pid = p.get("patent_id") or p.get("patent_number") or p.get("patent_title", "")
        if pid and pid not in seen:
            seen.add(pid)
            unique_patents.append(p)

    total_found = len(unique_patents)
    print(f"Ukupno jedinstvenih patenata: {total_found}")

    if not unique_patents:
        return SearchResponse(
            description=description,
            keywords=keywords,
            cpc_classes=cpc_classes,
            search_summary=search_summary,
            total_found=0,
            similar_patents=[],
            has_high_similarity=False,
            message="Nije pronađen nijedan patent u USPTO bazi koji odgovara tvojoj ideji."
        )

    # Korak 3: AI analiza sličnosti
    ai_results = analyze_similarity(description, unique_patents)
    print(f"AI analiza: {len(ai_results)} sličnih patenata")

    # Mapiranje u response shemu
    similar_patents: List[SimilarPatent] = []
    for r in ai_results:
        original = r.get("original", {})
        # Dohvati broj patenta - PatentsView v1 koristi patent_id
        num = (
            original.get("patent_id")
            or r.get("patent_broj", "")
            or ""
        )
        # Očisti num od razmaka i specijalnih znakova
        num = str(num).strip().split(" ")[0].split(",")[0]
        
        # Dohvati assignee iz nested strukture
        assignees = original.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization", "") if assignees else None

        similar_patents.append(SimilarPatent(
            patent_number=num,
            title=original.get("patent_title", "N/A"),
            abstract=(original.get("patent_abstract", "") or "")[:600],
            assignee=assignee,
            publication_date=original.get("patent_date"),
            similarity_percent=r.get("similarity_percent", 0),
            similarity_level=r.get("similarity_level", "NISKA"),
            explanation=r.get("explanation", ""),
            overlapping_features=r.get("overlapping_features", []),
            differences=r.get("differences", []),
            uspto_link=f"https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/{num}"
        ))

    has_high = any(p.similarity_percent >= 70 for p in similar_patents)

    if not similar_patents:
        message = (
            f"Pretraga je pronašla {total_found} patenata, ali nijedan nema "
            "dovoljnu sličnost (>30%) s tvojom idejom."
        )
    elif has_high:
        message = (
            f"Pronađeni su patenti s visokom sličnošću (≥70%)! "
            "Preporučuje se konzultacija s patent odvjetnikom."
        )
    else:
        message = (
            f"Pronađeni su djelomično slični patenti. "
            "Tvoja ideja može biti dovoljno različita, ali savjetuj se s patent odvjetnikom."
        )

    return SearchResponse(
        description=description,
        keywords=keywords,
        cpc_classes=cpc_classes,
        search_summary=search_summary,
        total_found=total_found,
        similar_patents=similar_patents,
        has_high_similarity=has_high,
        message=message
    )