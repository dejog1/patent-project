from app.db.session import Base, engine
from app.models import patent, query

from dotenv import load_dotenv
load_dotenv()


def init_db():
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Done.")

if __name__ == "__main__":
    init_db()
