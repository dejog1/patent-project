from typing import List, Tuple
import numpy as np  # type: ignore

from app.services.embedding_service import encode_texts

def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """
    Compute cosine similarity between two 1D vectors.
    If vectors are zero-length, return 0.0.
    """
    if np.linalg.norm(vec_a) == 0 or np.linalg.norm(vec_b) == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (np.linalg.norm(vec_a) * np.linalg.norm(vec_b)))

def rank_candidates(
    query_text: str,
    candidate_texts: List[str],
) -> List[Tuple[int, float]]:
    """
    Given a query text and list of candidate texts, compute cosine similarity
    and return a list of (index, score) sorted by score descending.
    """
    if not candidate_texts:
        return []

    all_texts = [query_text] + candidate_texts
    embeddings = encode_texts(all_texts)
    query_emb = embeddings[0]
    candidate_embs = embeddings[1:]

    scores: List[Tuple[int, float]] = []
    for idx, emb in enumerate(candidate_embs):
        score = cosine_similarity(query_emb, emb)
        scores.append((idx, score))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores
