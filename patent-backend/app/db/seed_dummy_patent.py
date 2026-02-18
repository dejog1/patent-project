from app.db.session import SessionLocal
from app.models.patent import Patent, LegalStatusEnum

def seed_dummy_patent():
    db = SessionLocal()
    try:
        existing = db.query(Patent).filter_by(publication_number="DUMMY-REAL-001").first()
        if existing:
            print("Dummy patent already exists.")
            return

        p = Patent(
            publication_number="DUMMY-REAL-001",
            application_number=None,
            title="Test automotive data connector patent",
            abstract="A test patent representing an automotive data connector used for in-vehicle communication.",
            assignee="Test Corp",
            jurisdiction="EP",
            ipc_classes="B60R16/023",
            cpc_classes=None,
            legal_status=LegalStatusEnum.UNKNOWN,
            source="LOCAL_TEST",
            raw_source_id="LOCAL_DUMMY_1",
        )
        db.add(p)
        db.commit()
        print("Inserted dummy patent.")
    finally:
        db.close()

if __name__ == "__main__":
    seed_dummy_patent()
