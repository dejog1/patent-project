from typing import List
import os
from sentence_transformers import SentenceTransformer
import numpy as np

_MODEL: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    """
    Lazy-load SentenceTransformer model (jedan globalni instance u procesu).
    """
    global _MODEL
    if _MODEL is None:
        model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        _MODEL = SentenceTransformer(model_name)
    return _MODEL


def encode_text(text: str) -> List[float]:
    """
    Vrati embedding za jedan tekst kao plain Python list[float],
    spreman za JSON / bazu.
    """
    model = get_embedding_model()
    emb = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
    # emb je numpy array -> cast u list radi JSON / SQLAlchemy
    return emb.astype(float).tolist()


def encode_texts(texts: List[str]) -> List[List[float]]:
    """
    Batch verzija – za buduće optimizacije (više patenata odjednom).
    """
    model = get_embedding_model()
    embs = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return [e.astype(float).tolist() for e in embs]
