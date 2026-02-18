from pydantic import BaseModel
from typing import Optional

class QueryRequest(BaseModel):
    keywords: Optional[str] = None
    description: str
    domain: Optional[str] = None
