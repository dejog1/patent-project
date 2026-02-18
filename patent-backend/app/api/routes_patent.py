from fastapi import APIRouter

router = APIRouter()

@router.get("/patent/{patent_id}")
async def get_patent(patent_id: str):
    # TODO: dohvat iz baze
    return {"patent_id": patent_id, "detail": "Not implemented yet"}
