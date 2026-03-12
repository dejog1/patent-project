from fastapi import APIRouter, HTTPException
from app.schemas.patent import SearchRequest, SearchResponse
from app.services.search_service import run_patent_search

router = APIRouter()


@router.post("/", response_model=SearchResponse)
async def search_patents(request: SearchRequest):
    """
    Search patents in USPTO, EPO, or both databases.
    source: "uspto" | "epo" | "both"
    """
    if len(request.description.strip()) < 10:
        raise HTTPException(status_code=400, detail="Description must be at least 10 characters.")

    valid_sources = ("uspto", "epo", "both", "google")
    source = (request.source or "both").lower()
    if source not in valid_sources:
        raise HTTPException(status_code=400, detail=f"source must be one of: {valid_sources}")

    try:
        result = run_patent_search(request.description, search_source=source)
        return result
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")