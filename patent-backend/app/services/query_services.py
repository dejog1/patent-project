from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.models.patent import Patent
from app.services.embedding_service import encode_text
from app.services.similarity_service import rank_patents_by_similarity


def run_similarity_search(
    db: Session,
    description: str,
    min_score: float = 0.50,
) -> List[Dict[str, Any]]:
    """
    1) napravi embedding korisničkog opisa,
    2) pročita patente iz baze,
    3) izračuna similarity i vrati sortiranu listu dictova.
    """
    # 1. embedding upita
    query_emb = encode_text(description)

    # 2. dohvat svih patenata (za sad simple; kasnije možemo filtrirati po domeni, jurisdikciji itd.)
    patents: List[Patent] = db.query(Patent).all()

    # 3. pripremi listu (id, embedding) – za sada ćemo koristiti abstract ili title kao proxy
    pairs = []
    for p in patents:
        # jednostavna verzija: embedding se računa na licu mjesta iz title+abstract
        # (kasnije ćemo embeddinge spremati u posebnu tablicu)
        text = (p.title or "") + "\n" + (p.abstract or "")
        emb = encode_text(text)
        pairs.append((p.id, emb))

    # 4. rangiranje
    ranked = rank_patents_by_similarity(query_emb, pairs, min_score=min_score)

    return ranked
