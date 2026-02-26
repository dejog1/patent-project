from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import patents, search
from app.db.session import engine, Base
from app.integrations.uspto_client import search_simple_test

search_simple_test()

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Patent Search API - Data Connectivity",
    description="Pretraga USPTO baze patenata za data connectivity ideje",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patents.router, prefix="/api/patents", tags=["patents"])
app.include_router(search.router, prefix="/api/search", tags=["search"])

@app.get("/")
def root():
    return {"status": "ok", "message": "Patent Search API - Data Connectivity"}

@app.get("/health")
def health():
    return {"status": "healthy"}
