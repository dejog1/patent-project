from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv  # new

from app.api import routes_query, routes_patent

load_dotenv()

app = FastAPI(title="Patent Similarity Backend", version="0.1.0")

# Allow frontend to call the API from http://localhost:5173 (Vite dev server)
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_query.router, prefix="/api", tags=["query"])
app.include_router(routes_patent.router, prefix="/api", tags=["patent"])

@app.get("/")
def root():
    return {"message": "Patent similarity API running"}
