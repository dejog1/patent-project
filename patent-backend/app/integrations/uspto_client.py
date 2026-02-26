import os
import time
import httpx
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

PATENTSVIEW_URL = "https://search.patentsview.org/api/v1/patent/"

FIELDS = [
    "patent_id",
    "patent_title",
    "patent_date",
    "patent_abstract",
    "assignees.assignee_organization",
    "inventors.inventor_name_first",
    "inventors.inventor_name_last",
]


def get_uspto_client() -> httpx.Client:
    api_key = os.getenv("USPTO_API_KEY")
    if not api_key:
        raise RuntimeError("USPTO_API_KEY is not set in .env file!")
    return httpx.Client(
        headers={
            "X-Api-Key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        timeout=60.0
    )


def _post(client: httpx.Client, payload: dict) -> List[Dict[str, Any]]:
    """
    POST to PatentsView API and return list of patents.
    Always sorts by patent_date DESC — default sort is patent_id ASC which
    returns the same oldest patents every time.
    """
    if "o" in payload:
        payload["o"].setdefault("sort", [{"patent_date": "desc"}])
    else:
        payload["o"] = {"sort": [{"patent_date": "desc"}]}

    try:
        resp = client.post(PATENTSVIEW_URL, json=payload)

        if resp.status_code in (400, 422):
            reason = resp.headers.get("x-status-reason", "")
            print(f"[USPTO 400] reason={reason!r} | query={str(payload.get('q', ''))[:150]}")
            print(f"[USPTO 400] body: {resp.text[:300]}")
            return []

        resp.raise_for_status()
        data = resp.json()
        patents = data.get("patents") or data.get("data") or []
        print(f"[USPTO OK] {len(patents)} patents | q={str(payload.get('q', ''))[:80]}")
        return patents

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            raise RuntimeError("USPTO API Key is invalid!")
        if e.response.status_code == 429:
            print("[USPTO] Rate limit hit, waiting 5s...")
            time.sleep(5)
        print(f"[USPTO HTTP error] {e.response.status_code}: {e.response.text[:200]}")
        return []
    except Exception as e:
        print(f"[USPTO error] {type(e).__name__}: {e}")
        return []


def search_by_phrase(keyword: str, max_results: int = 100) -> List[Dict[str, Any]]:
    """
    Search for an exact phrase in title or abstract.
    Only effective for short phrases (2-3 words) that actually appear in patents.
    """
    results = []
    client = get_uspto_client()
    try:
        for field in ("patent_title", "patent_abstract"):
            payload = {
                "q": {"_text_phrase": {field: keyword}},
                "f": FIELDS,
                "o": {"per_page": max_results},
            }
            results.extend(_post(client, payload))
            time.sleep(0.3)
    finally:
        client.close()
    return results


def search_by_concept_group(terms: List[str], max_results: int = 100) -> List[Dict[str, Any]]:
    """
    Search for patents where ALL terms appear together (AND logic).
    This is the most powerful search — finds patents that discuss all aspects
    of the concept even if the exact phrase doesn't appear.

    Example: terms=["wireless", "connector", "encryption"]
    Finds patents where title+abstract contains wireless AND connector AND encryption.
    """
    if not terms:
        return []

    results = []
    client = get_uspto_client()
    try:
        # AND across abstract (most detail is in abstract)
        and_q = {"_and": [{"_text_any": {"patent_abstract": t}} for t in terms]}
        payload = {"q": and_q, "f": FIELDS, "o": {"per_page": max_results}}
        results.extend(_post(client, payload))
        time.sleep(0.3)

        # AND across title (fewer results but very precise)
        and_q_title = {"_and": [{"_text_any": {"patent_title": t}} for t in terms]}
        payload2 = {"q": and_q_title, "f": FIELDS, "o": {"per_page": max_results}}
        results.extend(_post(client, payload2))
        time.sleep(0.3)

    finally:
        client.close()
    return results


def search_by_cpc(cpc_code: str, max_results: int = 100) -> List[Dict[str, Any]]:
    """
    Search by CPC classification code.
    Tries exact subgroup (e.g. 'H04W12/12') first, then group prefix fallback.
    """
    client = get_uspto_client()
    try:
        # Attempt 1: exact subgroup
        payload = {
            "q": {"_eq": {"cpc_at_issue.cpc_subgroup_id": cpc_code}},
            "f": FIELDS,
            "o": {"per_page": max_results},
        }
        results = _post(client, payload)

        # Attempt 2: group prefix fallback
        if not results:
            group = cpc_code.split("/")[0]
            payload2 = {
                "q": {"_begins": {"cpc_at_issue.cpc_group_id": group}},
                "f": FIELDS,
                "o": {"per_page": max_results},
            }
            results = _post(client, payload2)

        return results
    finally:
        client.close()


def search_simple_test() -> bool:
    """Quick sanity check — verifies the API key and connection are working."""
    client = get_uspto_client()
    try:
        payload = {
            "q": {"_gte": {"patent_year": 2023}},
            "f": ["patent_id", "patent_title"],
            "o": {"per_page": 3},
        }
        results = _post(client, payload)
        print(f"[TEST] API test: received {len(results)} patents")
        return len(results) > 0
    finally:
        client.close()