from typing import List, Tuple, Dict, Any
import math


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """
    Jednostavna cosine similarity za dva vektora.
    Pretpostavljamo da su već normalizirani (što radi embedding_service),
    ali svejedno računamo generički.
    """
    if not a or not b or len(a) != len(b):
        return 0.0

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def label_similarity(score: float) -> str:
    """
    Pragovi iz arhitekture:
    - >= 0.80: HIGH
    - >= 0.65: MODERATE
    - >= 0.50: LOW
    - < 0.50: IGNORED (obično filtriramo van)
    """
    if score >= 0.80:
        return "HIGH"
    if score >= 0.65:
        return "MODERATE"
    if score >= 0.50:
        return "LOW"
    return "IGNORED"


def rank_patents_by_similarity(
    query_emb: List[float],
    patent_embeddings: List[Tuple[Any, List[float]]],
    min_score: float = 0.50,
) -> List[Dict[str, Any]]:
    """
    Ulaz:
      - query_emb: embedding korisničkog upita
      - patent_embeddings: lista (patent_id, embedding_list)
    Izlaz:
      - sortirana lista dictova sa score + label, filtrirana po min_score.
    """
    results: List[Dict[str, Any]] = []

    for patent_id, emb in patent_embeddings:
        score = cosine_similarity(query_emb, emb)
        if score < min_score:
            continue
        label = label_similarity(score)
        if label == "IGNORED":
            continue

        results.append(
            {
                "patent_id": patent_id,
                "similarity_score": score,
                "similarity_label": label,
            }
        )

    # sort opadajuće po score
    results.sort(key=lambda x: x["similarity_score"], reverse=True)
    return results


# Backwards compatible alias – stari kod još može zvati rank_candidates
def rank_candidates(*args, **kwargs):
    return rank_patents_by_similarity(*args, **kwargs)
