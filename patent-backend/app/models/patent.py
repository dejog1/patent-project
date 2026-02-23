import uuid
import enum
from sqlalchemy import Column, String, Text, Date, Enum, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.db.session import Base


class LegalStatusEnum(str, enum.Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    PENDING = "PENDING"
    UNKNOWN = "UNKNOWN"


class Patent(Base):
    __tablename__ = "patents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    publication_number = Column(String, unique=True, index=True, nullable=False)
    application_number = Column(String, nullable=True)
    title = Column(String, nullable=False)
    abstract = Column(Text, nullable=True)
    assignee = Column(String, nullable=True)
    inventors = Column(String, nullable=True)
    jurisdiction = Column(String, nullable=True)
    ipc_classes = Column(String, nullable=True)
    cpc_classes = Column(String, nullable=True)
    priority_date = Column(Date, nullable=True)
    filing_date = Column(Date, nullable=True)
    publication_date = Column(Date, nullable=True)
    legal_status = Column(Enum(LegalStatusEnum), default=LegalStatusEnum.UNKNOWN)
    source = Column(String, nullable=True)
    raw_source_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class SearchQuery(Base):
    __tablename__ = "search_queries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_description = Column(Text, nullable=False)
    keywords_extracted = Column(Text, nullable=True)   # JSON string
    cpc_classes_used = Column(String, nullable=True)
    results_count = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
