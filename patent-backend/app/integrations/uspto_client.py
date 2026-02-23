import os
import time
import httpx
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

PATENTSVIEW_URL = "https://search.patentsview.org/api/v1/patent/"

# Točna imena polja prema Swagger dokumentaciji
FIELDS = [
    "patent_id",
    "patent_number",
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
        raise RuntimeError("USPTO_API_KEY nije postavljen u .env datoteci!")
    return httpx.Client(
        headers={
            "X-Api-Key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        timeout=60.0
    )


def _post(client: httpx.Client, payload: dict) -> List[Dict[str, Any]]:
    try:
        resp = client.post(PATENTSVIEW_URL, json=payload)
        reason = resp.headers.get("x-status-reason", "")
        reason_code = resp.headers.get("x-status-reason-code", "")
        if resp.status_code in (400, 422):
            print(f"USPTO 400 | reason: {reason} | code: {reason_code} | body: {resp.text[:200]}")
            return []
        resp.raise_for_status()
        data = resp.json()
        patents = data.get("patents") or []
        print(f"USPTO OK: {len(patents)} patenata")
        return patents
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            raise RuntimeError("USPTO API Key je neispravan!")
        print(f"USPTO HTTP error: {e.response.status_code}")
        return []
    except Exception as e:
        print(f"USPTO error: {e}")
        return []


def search_by_keywords(keywords: List[str], max_results: int = 25) -> List[Dict[str, Any]]:
    results = []
    client = get_uspto_client()

    try:
        # Pretraga po naslovu - jedan keyword po zahtjevu
        for kw in keywords[:4]:
            payload = {
                "q": {"_text_any": {"patent_title": kw}},
                "f": FIELDS,
                "o": {"size": 8, "exclude_withdrawn": True},
            }
            found = _post(client, payload)
            results.extend(found)
            time.sleep(0.3)

        # Fallback: pretraga apstrakta
        if not results:
            for kw in keywords[:3]:
                payload = {
                    "q": {"_text_any": {"patent_abstract": kw}},
                    "f": FIELDS,
                    "o": {"size": 8, "exclude_withdrawn": True},
                }
                found = _post(client, payload)
                results.extend(found)
                time.sleep(0.3)

    finally:
        client.close()

    return results


def search_by_cpc(cpc_prefix: str, max_results: int = 10) -> List[Dict[str, Any]]:
    client = get_uspto_client()
    try:
        payload = {
            "q": {"_begins": {"cpc_at_issue.cpc_group_id": cpc_prefix}},
            "f": FIELDS,
            "o": {"size": max_results, "exclude_withdrawn": True},
        }
        return _post(client, payload)
    finally:
        client.close()


def normalize_patent(raw: Dict[str, Any]) -> Dict[str, Any]:
    assignees = raw.get("assignees", []) or []
    assignee = assignees[0].get("assignee_organization", "") if assignees else ""

    inventors = raw.get("inventors", []) or []
    inventor_names = []
    for inv in inventors:
        first = inv.get("inventor_name_first", "") or ""
        last = inv.get("inventor_name_last", "") or ""
        name = f"{first} {last}".strip()
        if name:
            inventor_names.append(name)

    return {
        "patent_number": raw.get("patent_number", ""),
        "patent_title": raw.get("patent_title", ""),
        "patent_abstract": raw.get("patent_abstract", ""),
        "assignee_organization": assignee,
        "patent_date": raw.get("patent_date"),
        "inventors": ", ".join(inventor_names) if inventor_names else None,
    }