from typing import Generator

from app.db.session import SessionLocal

def get_db() -> Generator:
    """
    Dependency that provides a SQLAlchemy DB session.
    It opens a session for each request and closes it afterwards.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
