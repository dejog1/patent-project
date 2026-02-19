import os
from typing import List, Dict, Any
import httpx

# Read key once from env
USPTO_API_KEY = os.getenv("USPTO_API_KEY")

PATENTSEARCH_URL = "https://search.patentsview.org/api/v1/patent/"

def get_uspto_client() -> httpx.Client:
    if not USPTO_API_KEY:
        raise RuntimeError("USPTO_API_KEY must be set in environment or .env")

    headers = {
        "X-Api-Key": USPTO_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    return httpx.Client(headers=headers, timeout=30.0)



def search_automotive_connectors_us(max_results: int = 10) -> List[Dict[str, Any]]:
    client = get_uspto_client()

    body = {
        "q": {
            "_and": [
                {"_text_any": {"patent_title": "vehicle car automotive connector"}},
                {"_gte": {"patent_year": 2000}},
            ]
        },
        "f": [
            "patent_id",
            "patent_number",
            "patent_title",
            "patent_abstract",
            "patent_date",
            "assignee_organization",
            "patent_type",
        ],
        "o": {
            "per_page": max_results,
            "page": 1,
        },
    }

    resp = client.post(PATENTSEARCH_URL, json=body)
    resp.raise_for_status()
    data = resp.json()

    patents = data.get("patents", [])
    results: List[Dict[str, Any]] = []

    for p in patents:
        assignees = p.get("assignee_organization") or []
        assignee = assignees[0] if assignees else None

        results.append(
            {
                "publication_number": p.get("patent_number"),
                "title": p.get("patent_title"),
                "abstract": p.get("patent_abstract"),
                "assignee": assignee,
                "jurisdiction": "US",
                "publication_date": p.get("patent_date"),
            }
        )

    return results
