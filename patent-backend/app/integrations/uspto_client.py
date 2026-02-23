import os
from typing import List, Dict, Any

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
    client = get_uspto_client()

    body = {
        "q": {"_gte": {"patent_year": 2020}},
        "f": ["patent_id", "patent_title"],
        "o": {"per_page": max_results, "page": 1},
    }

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

def main():
    res = search_automotive_connectors_us(max_results=3)
    print("Fetched:", len(res))
    if res:
        print("First:", res[0])

if __name__ == "__main__":
    main()