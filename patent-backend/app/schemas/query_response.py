from pydantic import BaseModel
from typing import List, Optional

class PatentResult(BaseModel):
    patent_id: str
    publication_number: str
    title: str
    assignee: Optional[str] = None
    jurisdiction: Optional[str] = None
    publication_date: Optional[str] = None
    legal_status: Optional[str] = None
    similarity_score: float
    similarity_label: str
    explanation: str

class QuerySummary(BaseModel):
    num_candidates: int
    num_above_threshold: int
    similarity_threshold_used: float
    note: str

class QueryResponse(BaseModel):
    query_id: str
    summary: QuerySummary
    results: List[PatentResult]
