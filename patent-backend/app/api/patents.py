from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.models.patent import Patent
from app.schemas.patent_schema import PatentResponse

router = APIRouter()


@router.get("/", response_model=List[PatentResponse])
def list_patents(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """Dohvati sve patente iz lokalne baze (cache)."""
    return db.query(Patent).offset(skip).limit(limit).all()


@router.get("/{publication_number}", response_model=PatentResponse)
def get_patent(publication_number: str, db: Session = Depends(get_db)):
    """Dohvati jedan patent po broju publikacije."""
    patent = db.query(Patent).filter(
        Patent.publication_number == publication_number
    ).first()
    if not patent:
        raise HTTPException(status_code=404, detail="Patent nije pronađen.")
    return patent


@router.get("/count/total")
def count_patents(db: Session = Depends(get_db)):
    """Broj patenata u lokalnoj bazi."""
    count = db.query(Patent).count()
    return {"total": count}
