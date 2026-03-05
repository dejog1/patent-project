"""
search_service.py

Patent search flow — koristi Google Patents (SerpApi) kao jedini izvor.
Pokriva: USPTO, EPO, WIPO, DPMA, JPO, CNIPA i 90+ ureda u jednom pozivu.

Flow:
  1. AI ekstraktira keywords + CPC klase iz opisa
  2. Google Patents search (1 API poziv → 100 patenata s title+abstract)
  3. Quick score (keyword match u title/abstract)
  4. AI analiza sličnosti (top 60)
  5. Build response s PDF linkom i bazom
"""

import time
from typing import List, Dict, Any

from app.integrations.google_patents_client import search_google_patents_multi_page
from app.services.ai_service import extract_search_keywords, analyze_similarity
from app.schemas.patent_schema import SearchResponse, SimilarPatent


def _deduplicate(patents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    unique = []
    for p in patents:
        pid = p.get("patent_id") or p.get("publication_number") or p.get("patent_title", "")
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(p)
    return unique


def run_patent_search(description: str, search_source: str = "google") -> SearchResponse:
    """
    Patent search flow koristeći Google Patents (SerpApi).

    Jedan API poziv vraća do 100 patenata iz svih glavnih baza (US, EP, WO, DE, JP, CN...).
    Svaki rezultat odmah sadrži: title, snippet(abstract), pdf_url, bazu, datum, assignee.
    Nema biblio fetcha, nema CQL buildinga, nema OAuth tokena.
    """
    t0 = time.time()

    # --- Step 1: AI keyword extraction ---
    keywords_data = extract_search_keywords(description)
    keywords: List[str] = keywords_data.get("keywords", [])
    cpc_classes: List[str] = keywords_data.get("cpc_classes", [])
    search_summary: str = keywords_data.get("search_summary", "")

    print(f"[SEARCH] Keywords: {keywords}")
    print(f"[SEARCH] CPC: {cpc_classes}")

    # --- Step 2: Google Patents search ---
    print(f"[SEARCH] Google Patents: starting... | t={time.time()-t0:.1f}s")

    raw_patents = search_google_patents_multi_page(
        keywords=keywords,
        cpc_classes=cpc_classes,
        max_results=100,  # 1 API poziv = 1 SerpApi kredit
    )

    print(f"[SEARCH] Google Patents: {len(raw_patents)} patenata | t={time.time()-t0:.1f}s")

    # --- Step 3: Deduplikacija ---
    unique_patents = _deduplicate(raw_patents)
    total_found = len(unique_patents)
    print(f"[SEARCH] Unique: {total_found} | t={time.time()-t0:.1f}s")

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
            source="google",
        )

    # --- Step 4: Quick score + AI analiza ---
    def quick_score(p: Dict[str, Any]) -> int:
        title = p.get("patent_title", "") or ""
        abstract = p.get("patent_abstract", "") or ""
        text = f"{title} {abstract}".lower()
        return sum(1 for kw in keywords if kw.lower() in text)

    unique_patents.sort(key=quick_score, reverse=True)

    top_for_ai = unique_patents[:60]
    print(f"[SEARCH] Sending top {len(top_for_ai)} to AI analysis | t={time.time()-t0:.1f}s")

    ai_results = analyze_similarity(description, top_for_ai)
    print(f"[SEARCH] AI done: {len(ai_results)} similar | t={time.time()-t0:.1f}s")

    # --- Step 5: Build response ---
    similar_patents: List[SimilarPatent] = []

    for r in ai_results:
        original = r.get("original", {})

        pub_number = original.get("publication_number") or original.get("patent_id", "")
        database = original.get("source", "Unknown")
        assignees = original.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization") if assignees else None

        # PDF link — Google Patents API vraća direktan link
        pdf_url = original.get("pdf_url", "")
        if not pdf_url:
            pdf_url = original.get("patent_link", "") or f"https://patents.google.com/patent/{pub_number}/en"

        similar_patents.append(SimilarPatent(
            patent_number=pub_number,
            title=original.get("patent_title", "N/A"),
            abstract=(original.get("patent_abstract") or "")[:600],
            assignee=assignee,
            publication_date=original.get("patent_date"),
            similarity_percent=r.get("similarity_percent", 0),
            similarity_level="HIGH" if r.get("similarity_percent", 0) >= 75 else "MODERATE",
            explanation=r.get("explanation", ""),
            overlapping_features=r.get("overlapping_features", []),
            differences=r.get("differences", []),
            uspto_link=pdf_url,
            source=database,
        ))

    total_time = time.time() - t0

    db_counts: Dict[str, int] = {}
    for p in similar_patents:
        db_counts[p.source] = db_counts.get(p.source, 0) + 1
    db_summary = " | ".join(f"{k}: {v}" for k, v in sorted(db_counts.items()))

    if not similar_patents:
        message = (
            f"Pretraženo {total_found} patenata za {total_time:.0f}s (Google Patents). "
            "Nije pronađen patent s >=60% sličnosti. "
            "Ideja možda je nova — konzultiraj patentnog zastupnika."
        )
    else:
        message = (
            f"Pronadeno {len(similar_patents)} slicnih patenata "
            f"od {total_found} pretrazenih za {total_time:.0f}s. "
            f"Baze: {db_summary}. "
            "Konzultiraj patentnog zastupnika."
        )

    return SearchResponse(
        description=description,
        keywords=keywords,
        cpc_classes=cpc_classes,
        search_summary=search_summary,
        total_found=total_found,
        similar_patents=similar_patents,
        has_high_similarity=len(similar_patents) > 0,
        message=message,
        source="google",
    )