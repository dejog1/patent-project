from fastapi import APIRouter
from app.schemas.query_request import QueryRequest
from app.schemas.query_response import QueryResponse, QuerySummary, PatentResult

router = APIRouter()

@router.post("/query", response_model=QueryResponse)
async def run_query(request: QueryRequest):
    # TODO: prava logika (input processing, API pozivi, similarity)
    dummy_result = PatentResult(
        patent_id="demo-id",
        publication_number="DEMO123",
        title="Demo patent",
        assignee=None,
        jurisdiction=None,
        publication_date=None,
        legal_status=None,
        similarity_score=0.0,
        similarity_label="LOW",
        explanation="This is a placeholder result."
    )
    summary = QuerySummary(
        num_candidates=1,
        num_above_threshold=0,
        similarity_threshold_used=0.65,
        note="Demo response, logic not implemented yet."
    )
    return QueryResponse(
        query_id="demo-query",
        summary=summary,
        results=[dummy_result]
    )
