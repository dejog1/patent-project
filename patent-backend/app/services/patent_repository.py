from typing import List
from sqlalchemy.orm import Session

from app.models.patent import Patent

def get_all_patents(db: Session, limit: int = 50) -> List[Patent]:
    """
    Return up to `limit` patents from the database.
    For now we keep it simple; later we can add filters.
    """
    return db.query(Patent).limit(limit).all()
