from sqlalchemy import Column, String, Date, Enum, Text
from sqlalchemy.dialects.postgresql import UUID
import uuid
import enum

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
    jurisdiction = Column(String, nullable=True)
    ipc_classes = Column(String, nullable=True)  # comma-separated for now
    cpc_classes = Column(String, nullable=True)
    priority_date = Column(Date, nullable=True)
    filing_date = Column(Date, nullable=True)
    publication_date = Column(Date, nullable=True)
    legal_status = Column(Enum(LegalStatusEnum), default=LegalStatusEnum.UNKNOWN)
    source = Column(String, nullable=True)        # e.g. "EPO_OPS", "USPTO"
    raw_source_id = Column(String, nullable=True) # original id from the API
