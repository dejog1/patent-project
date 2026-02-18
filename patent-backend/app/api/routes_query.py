from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.schemas.query_request import QueryRequest
from app.schemas.query_response import QueryResponse, QuerySummary, PatentResult
from app.deps import get_db
from app.models.query import SearchQuery
from app.services.similarity_service import rank_candidates

router = APIRouter()

# Temporary in-memory dummy "patents"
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
    # 1) Store the incoming query
    db_query = SearchQuery(
        raw_keywords=request.keywords,
        raw_description=request.description,
        normalized_text=request.description.lower(),
        domain=request.domain,
    )
    db.add(db_query)
    db.commit()
    db.refresh(db_query)

    # 2) Prepare candidate texts from dummy patents
    candidate_texts: List[str] = []
    for p in DUMMY_PATENTS:
        text = f"{p['title']}. {p['description']}"
        candidate_texts.append(text)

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
        patent_data = DUMMY_PATENTS[idx]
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
            patent_id=patent_data["publication_number"],
            publication_number=patent_data["publication_number"],
            title=patent_data["title"],
            assignee=patent_data["assignee"],
            jurisdiction=patent_data["jurisdiction"],
            publication_date=None,
            legal_status=patent_data["legal_status"],
            similarity_score=score,
            similarity_label=similarity_label,
            explanation=explanation,
        )
        results.append(result)

    summary = QuerySummary(
        num_candidates=len(DUMMY_PATENTS),
        num_above_threshold=num_above_threshold,
        similarity_threshold_used=threshold,
        note=(
            "Semantic similarity is computed with sentence embeddings and cosine similarity "
            "using a local embedding model. No real patent databases are queried yet."
        ),
    )

    return QueryResponse(
        query_id=str(db_query.id),
        summary=summary,
        results=results,
    )
