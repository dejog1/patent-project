from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
import uuid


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


# ─── Search schemas ───────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    description: str  # Korisnikov opis ideje


class SimilarPatent(BaseModel):
    patent_number: str
    title: str
    abstract: Optional[str] = None
    assignee: Optional[str] = None
    publication_date: Optional[str] = None
    similarity_percent: int
    similarity_level: str          # VISOKA / SREDNJA / NISKA
    explanation: str
    overlapping_features: List[str] = []
    differences: List[str] = []
    uspto_link: str


class SearchResponse(BaseModel):
    description: str
    keywords: List[str]
    cpc_classes: List[str]
    search_summary: str
    total_found: int
    similar_patents: List[SimilarPatent]
    has_high_similarity: bool      # True ako ijedan >= 70%
    message: str                   # Poruka korisniku
