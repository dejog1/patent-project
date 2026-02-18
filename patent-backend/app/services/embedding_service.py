from sentence_transformers import SentenceTransformer
from typing import List
from functools import lru_cache
import numpy as np  # type: ignore

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    """
    Load the sentence-transformers model once and reuse it.
    """
    return SentenceTransformer(MODEL_NAME)

def encode_texts(texts: List[str]) -> np.ndarray:
    """
    Encode a list of texts into embeddings.
    Returns a 2D numpy array of shape (len(texts), dim).
    """
    model = get_model()
    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,  # already L2-normalized
    )
    return embeddings
