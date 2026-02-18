from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from app.db.session import Base

class SearchQuery(Base):
    __tablename__ = "search_queries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_keywords = Column(String, nullable=True)
    raw_description = Column(Text, nullable=False)
    normalized_text = Column(Text, nullable=True)
    domain = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
