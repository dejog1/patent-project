"""
app/schemas/patent.py

Pydantic modeli — definiraju strukturu JSON-a koji backend šalje frontendu.
Zamijeni stari app/schemas/patent.py s ovim fajlom.

Promjene u odnosu na staru verziju:
  - SearchRequest.source defaulta na "google" (umjesto "both")
  - SimilarPatent.source moze biti bilo koja baza: "USPTO"|"EPO"|"WIPO"|"DPMA"|"JPO"|"CNIPA"
  - SimilarPatent.database — isto polje kao source, alias za prikaz u UI-u
  - SimilarPatent.uspto_link — sad nosi direktan PDF link (ne samo USPTO)
"""

from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
import uuid


# ---------------------------------------------------------------------------
# DB model schemas (nepromijenjeno)
# ---------------------------------------------------------------------------

class PatentBase(BaseModel):
    publication_number: str
    title: str
    abstract: Optional[str] = None
    assignee: Optional[str] = None
    inventors: Optional[str] = None
    jurisdiction: Optional[str] = None
    ipc_classes: Optional[str] = None
    cpc_classes: Optional[str] = None
    publication_date: Optional[date] = None
    legal_status: Optional[str] = "UNKNOWN"
    source: Optional[str] = None


class PatentResponse(PatentBase):
    id: uuid.UUID
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Search schemas
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    description: str
    # "google" je jedini izvor — Google Patents pokriva USPTO, EPO, WIPO i 90+ ureda
    # Zadrzano kao Optional radi kompatibilnosti s postojecim API pozivima
    source: Optional[str] = "google"


class SimilarPatent(BaseModel):
    patent_number: str
    title: str
    abstract: Optional[str] = None
    assignee: Optional[str] = None
    publication_date: Optional[str] = None
    similarity_percent: int
    similarity_level: str
    explanation: str
    overlapping_features: List[str] = []
    differences: List[str] = []
    # Direktan link na PDF dokument patenta
    uspto_link: str
    # Baza iz koje je patent:
    # "US..." -> "USPTO" | "EP..." -> "EPO" | "WO..." -> "WIPO" | "DE..." -> "DPMA" | itd.
    source: Optional[str] = "Unknown"
    # Alias za source — oba polja nose isti podatak
    database: Optional[str] = None


class SearchResponse(BaseModel):
    description: str
    keywords: List[str]
    cpc_classes: List[str]
    search_summary: str
    total_found: int
    similar_patents: List[SimilarPatent]
    has_high_similarity: bool
    message: str
    source: Optional[str] = "google"