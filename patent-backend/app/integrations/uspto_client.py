import os
import argparse
from typing import List, Dict, Any, Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

PATENTSEARCH_URL = "https://search.patentsview.org/api/v1/patent/"


def get_uspto_client() -> httpx.Client:
    """
    Vrati httpx klijenta s ispravnim headerima za PatentSearch.
    """
    uspto_api_key = os.getenv("USPTO_API_KEY")
    if not uspto_api_key:
        raise RuntimeError("USPTO_API_KEY must be set in environment or .env")

    headers = {
        "X-Api-Key": uspto_api_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    return httpx.Client(headers=headers, timeout=30.0)


def search_automotive_connectors_us(max_results: int = 10) -> List[Dict[str, Any]]:
    """
    Minimalni demo fetch: year >= 2020, vraća patent_id + patent_title.
    """
    body = {
        "q": {"_gte": {"patent_year": 2020}},
        "f": ["patent_id", "patent_title"],
        "o": {"per_page": max_results, "page": 1},
    }

    with get_uspto_client() as client:
        resp = client.post(PATENTSEARCH_URL, json=body)
        resp.raise_for_status()
        data = resp.json()

    patents = data.get("patents", [])
    results: List[Dict[str, Any]] = []

    for p in patents:
        results.append(
            {
                "publication_number": p.get("patent_id"),  # OK za sada
                "title": p.get("patent_title"),
                "abstract": "",
                "assignee": None,
                "jurisdiction": "US",
                "publication_date": None,
            }
        )

    return results


def seed_uspto_demo_to_db(max_results: int = 100) -> Dict[str, int]:
    """
    Povuci USPTO demo patente i spremi u DB (dedupe po publication_number).
    """
    from app.db.session import SessionLocal
    from app.models.patent import Patent

    rows = search_automotive_connectors_us(max_results=max_results)

    db = SessionLocal()
    try:
        imported = 0
        skipped_existing = 0
        skipped_invalid = 0

        for r in rows:
            pubno = r.get("publication_number")
            title = r.get("title")

            if not pubno or not title:
                skipped_invalid += 1
                continue

            pubno_str = str(pubno)

            exists = db.query(Patent).filter_by(publication_number=pubno_str).first()
            if exists:
                skipped_existing += 1
                continue

            patent = Patent(
                publication_number=pubno_str,
                title=title,
                abstract=r.get("abstract") or "",
                assignee=r.get("assignee"),
                jurisdiction=r.get("jurisdiction") or "US",
                publication_date=None,          # nemamo u minimalnom fetchu
                source="USPTO",
                raw_source_id=pubno_str,        # original id iz API-ja
            )
            db.add(patent)
            imported += 1

        db.commit()
        return {
            "fetched": len(rows),
            "imported": imported,
            "skipped_existing": skipped_existing,
            "skipped_invalid": skipped_invalid,
        }
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="USPTO PatentSearch demo client")
    parser.add_argument("--max-results", type=int, default=100)
    parser.add_argument("--seed", action="store_true", help="Seed fetched patents into DB")
    parser.add_argument("--print-first", action="store_true", help="Print first fetched record")
    args = parser.parse_args(argv)

    if args.seed:
        stats = seed_uspto_demo_to_db(max_results=args.max_results)
        print("Seed stats:", stats)
        return

    res = search_automotive_connectors_us(max_results=args.max_results)
    print("Fetched:", len(res))
    if args.print_first and res:
        print("First:", res[0])


if __name__ == "__main__":
    main()
