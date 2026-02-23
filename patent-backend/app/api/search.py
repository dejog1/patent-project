from fastapi import APIRouter, HTTPException
from app.schemas.patent import SearchRequest, SearchResponse
from app.services.search_service import run_patent_search

router = APIRouter()


@router.post("/", response_model=SearchResponse)
async def search_patents(request: SearchRequest):
    """
    Glavna ruta za pretragu patenata.
    
    Prima opis ideje konektora za data connectivity,
    pretražuje USPTO bazu i vraća slične patente s AI analizom.
    """
    if len(request.description.strip()) < 10:
        raise HTTPException(status_code=400, detail="Opis mora imati najmanje 10 znakova.")

    try:
        result = run_patent_search(request.description)
        return result
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Interna greška: {str(e)}")
