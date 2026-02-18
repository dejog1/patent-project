from fastapi import FastAPI
from app.api import routes_query, routes_patent

app = FastAPI(title="Patent Similarity Backend", version="0.1.0")

app.include_router(routes_query.router, prefix="/api", tags=["query"])
app.include_router(routes_patent.router, prefix="/api", tags=["patent"])

@app.get("/")
def root():
    return {"message": "Patent similarity API running"}
