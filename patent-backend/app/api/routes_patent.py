# routes_patent.py
# USPTO demo fetch endpoint je uklonjen — sustav sada koristi Google Patents (SerpApi).
# Ovaj router ostaje za dohvat patenata iz lokalne DB cache.

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.deps import get_db
from app.models.patent import Patent, LegalStatusEnum

router = APIRouter()


@router.get("/patent/{patent_id}")
async def get_patent(patent_id: str, db: Session = Depends(get_db)):
    patent = db.query(Patent).filter(Patent.id == patent_id).first()
    if not patent:
        raise HTTPException(status_code=404, detail="Patent not found")
    return {
        "id": str(patent.id),
        "publication_number": patent.publication_number,
        "title": patent.title,
        "abstract": patent.abstract,
        "assignee": patent.assignee,
        "jurisdiction": patent.jurisdiction,
        "legal_status": patent.legal_status.value if patent.legal_status else "UNKNOWN",
    }