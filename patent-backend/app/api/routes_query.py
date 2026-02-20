from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.schemas.query_request import QueryRequest
from app.schemas.query_response import QueryResponse, QuerySummary, PatentResult
from app.deps import get_db
from app.models.query import SearchQuery
from app.models.patent import Patent
from app.services.similarity_service import rank_candidates
from app.services.patent_repository import get_all_patents
from app.models.patent import Patent


from app.services.query_services import run_similarity_search

router = APIRouter()

@router.post("/query", response_model=QueryResponse)
async def run_query(request: QueryRequest, db: Session = Depends(get_db)):
    ranked = run_similarity_search(db, description=request.description)

    results: list[PatentResult] = []
    for item in ranked:
        patent = db.query(Patent).get(item["patent_id"])
        if not patent:
            continue

        results.append(
            PatentResult(
                patent_id=str(patent.id),
                publication_number=patent.publication_number,
                title=patent.title,
                assignee=patent.assignee,
                jurisdiction=patent.jurisdiction,
                publication_date=(
                    patent.publication_date.isoformat()
                    if patent.publication_date
                    else None
                ),
                legal_status=(
                    patent.legal_status.value if patent.legal_status else "UNKNOWN"
                ),
                similarity_score=item["similarity_score"],
                similarity_label=item["similarity_label"],
                explanation="(TODO) Explanation will be generated later.",
            )
        )

    summary = QuerySummary(
        num_candidates=len(ranked),
        num_above_threshold=len(results),
        similarity_threshold_used=0.50,
        note="No legal conclusions – technical similarity only.",
    )

    return QueryResponse(
        query_id="demo",  # kasnije ćemo logirati u tablicu SearchQuery
        summary=summary,
        results=results,
    )


# Fallback in-memory dummy "patents"
DUMMY_PATENTS = [
    {
        "publication_number": "DUMMY001",
        "title": "Optical in-vehicle data connector for ADAS sensors",
        "description": "A fiber-optic connector and cable assembly to connect automotive ADAS sensors to an ECU with high-speed data transfer and EMI robustness.",
        "assignee": "Demo Corp A",
        "jurisdiction": "US",
        "legal_status": "UNKNOWN",
    },
    {
        "publication_number": "DUMMY002",
        "title": "Automotive Ethernet gateway module",
        "description": "A gateway that connects multiple automotive Ethernet segments in a vehicle, handling VLANs and time-sensitive networking for ECUs.",
        "assignee": "Demo Corp B",
        "jurisdiction": "EP",
        "legal_status": "UNKNOWN",
    },
    {
        "publication_number": "DUMMY003",
        "title": "Wireless OBD-II diagnostic connector",
        "description": "A wireless diagnostic adapter that plugs into the OBD-II data link connector of a vehicle, forwarding CAN bus data over Bluetooth or Wi-Fi.",
        "assignee": "Demo Corp C",
        "jurisdiction": "WO",
        "legal_status": "UNKNOWN",
    },
]

def label_similarity(score: float) -> str:
    if score >= 0.80:
        return "HIGH"
    if score >= 0.65:
        return "MODERATE"
    if score >= 0.50:
        return "LOW"
    return "VERY_LOW"

@router.post("/query", response_model=QueryResponse)
async def run_query(request: QueryRequest, db: Session = Depends(get_db)):
    # 1) Store incoming query
    db_query = SearchQuery(
        raw_keywords=request.keywords,
        raw_description=request.description,
        normalized_text=request.description.lower(),
        domain=request.domain,
    )
    db.add(db_query)
    db.commit()
    db.refresh(db_query)

    # 2) Load patents from DB
    db_patents: List[Patent] = get_all_patents(db=db, limit=50)

    # If DB has no patents yet, use fallback dummy patents
    candidate_texts: List[str] = []
    patent_meta_list: List[dict] = []

    if db_patents:
        # Build candidates from real Patent rows
        for p in db_patents:
            # Use title + abstract for similarity text
            text = f"{p.title or ''}. {p.abstract or ''}"
            candidate_texts.append(text)
            patent_meta_list.append(
                {
                    "patent_id": str(p.id),
                    "publication_number": p.publication_number,
                    "title": p.title,
                    "assignee": p.assignee or "Unknown",
                    "jurisdiction": p.jurisdiction or "Unknown",
                    "publication_date": p.publication_date.isoformat() if p.publication_date else None,
                    "legal_status": p.legal_status.value if p.legal_status else "UNKNOWN",
                }
            )
    else:
        # Fall back to in-memory dummy patents
        for p in DUMMY_PATENTS:
            text = f"{p['title']}. {p['description']}"
            candidate_texts.append(text)
            patent_meta_list.append(
                {
                    "patent_id": p["publication_number"],
                    "publication_number": p["publication_number"],
                    "title": p["title"],
                    "assignee": p["assignee"],
                    "jurisdiction": p["jurisdiction"],
                    "publication_date": None,
                    "legal_status": p["legal_status"],
                }
            )

    # 3) Compute similarity ranking
    scores = rank_candidates(
        query_text=request.description,
        candidate_texts=candidate_texts,
    )

    # 4) Build results
    results: List[PatentResult] = []
    num_above_threshold = 0
    threshold = 0.65

    for idx, score in scores:
        meta = patent_meta_list[idx]
        similarity_label = label_similarity(score)
        if score >= threshold:
            num_above_threshold += 1

        explanation = (
            f"This patent is considered {similarity_label.lower()} similar "
            f"to your description based on semantic overlap in the automotive "
            f"connector and in-vehicle data communication domain. "
            f"The similarity score is {score:.2f} (cosine similarity of text embeddings)."
        )

        result = PatentResult(
            patent_id=meta["patent_id"],
            publication_number=meta["publication_number"],
            title=meta["title"],
            assignee=meta["assignee"],
            jurisdiction=meta["jurisdiction"],
            publication_date=meta["publication_date"],
            legal_status=meta["legal_status"],
            similarity_score=score,
            similarity_label=similarity_label,
            explanation=explanation,
        )
        results.append(result)

    summary_note = (
        "Semantic similarity is computed with sentence embeddings and cosine similarity "
        "using a local embedding model. "
    )
    if db_patents:
        summary_note += "Patents are loaded from the local patent database (no external APIs yet)."
    else:
        summary_note += "No patents in the local database yet; using in-memory demo patents."

    summary = QuerySummary(
        num_candidates=len(candidate_texts),
        num_above_threshold=num_above_threshold,
        similarity_threshold_used=threshold,
        note=summary_note,
    )

    return QueryResponse(
        query_id=str(db_query.id),
        summary=summary,
        results=results,
    )
