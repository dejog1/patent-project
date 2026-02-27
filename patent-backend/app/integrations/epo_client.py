# epo_client.py
import os
import time
import base64
import re
from typing import List, Dict, Any, Optional, Tuple

import httpx
from dotenv import load_dotenv

# Load .env for local runs; in Docker, env is typically injected by compose/env_file
load_dotenv()

EPO_AUTH_URL = "https://ops.epo.org/3.2/auth/accesstoken"
EPO_SEARCH_URL = "https://ops.epo.org/3.2/rest-services/published-data/search"

# Token cache (OPS tokens ~20 min; refresh earlier)
_token_cache: Dict[str, Any] = {"token": None, "expires_at": 0}


def get_access_token() -> str:
    now = time.time()
    if _token_cache["token"] and now < _token_cache["expires_at"]:
        return _token_cache["token"]

    key = os.getenv("EPO_CONSUMER_KEY")
    secret = os.getenv("EPO_CONSUMER_SECRET")
    if not key or not secret:
        raise RuntimeError("EPO_CONSUMER_KEY and EPO_CONSUMER_SECRET must be set in .env!")

    credentials = base64.b64encode(f"{key}:{secret}".encode()).decode()

    resp = httpx.post(
        EPO_AUTH_URL,
        headers={
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data={"grant_type": "client_credentials"},
        timeout=30.0,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"EPO auth failed: {resp.status_code} {resp.text[:300]}")

    data = resp.json()
    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = now + 18 * 60
    print("[EPO] New access token obtained")
    return _token_cache["token"]


def _normalize_ws(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def _text_contains_keyword(text: str, keyword: str) -> bool:
    """
    Case-insensitive containment with basic word-boundary handling for single words.
    Multiword keywords use simple substring check.
    """
    text = (text or "").lower()
    kw = (keyword or "").strip().lower()
    if not kw:
        return False
    if " " in kw:
        return kw in text
    # single word -> word boundary
    return re.search(rf"\b{re.escape(kw)}\b", text) is not None


def _keyword_match_count(title: str, abstract: str, keywords: List[str]) -> int:
    text = f"{title or ''} {abstract or ''}".lower()
    cnt = 0
    for kw in keywords:
        if _text_contains_keyword(text, kw):
            cnt += 1
    return cnt


def _pick_docid(docids: Any, preferred: Tuple[str, ...] = ("docdb", "epodoc")) -> Dict[str, Any]:
    """
    publication-reference/document-id often comes as list with @document-id-type.
    Prefer docdb/epodoc to avoid collisions and dedupe issues.
    """
    if isinstance(docids, dict):
        docids = [docids]
    if not isinstance(docids, list):
        return {}
    for pref in preferred:
        for d in docids:
            if isinstance(d, dict) and d.get("@document-id-type") == pref:
                return d
    for d in docids:
        if isinstance(d, dict):
            return d
    return {}


def parse_epo_results(data: dict) -> List[Dict[str, Any]]:
    """
    Parse OPS biblio-search results into unified patent format.
    Uses docdb/epodoc id when available to reduce collisions.
    """
    patents: List[Dict[str, Any]] = []
    try:
        results = (
            data.get("ops:world-patent-data", {})
            .get("ops:biblio-search", {})
            .get("ops:search-result", {})
            .get("ops:publication-reference", [])
        )
        if isinstance(results, dict):
            results = [results]

        for ref in results:
            docid = _pick_docid(ref.get("document-id", []))

            country = (docid or {}).get("country", {}).get("$")
            docnum = (docid or {}).get("doc-number", {}).get("$")
            kind = (docid or {}).get("kind", {}).get("$") or ""
            pubdate = (docid or {}).get("date", {}).get("$")

            if not country or not docnum:
                continue

            patentid = f"{country}{docnum}{kind}".strip()

            patents.append(
                {
                    "patentid": patentid,
                    "patenttitle": "",
                    "patentabstract": "",
                    "patentdate": (
                        f"{pubdate[:4]}-{pubdate[4:6]}-{pubdate[6:]}"
                        if pubdate and len(pubdate) == 8
                        else pubdate
                    ),
                    "assignees": [],
                    "source": "EPO",
                    "jurisdiction": country,
                }
            )

    except Exception as e:
        print(f"[EPO] Parse error: {e}")

    return patents


def fetch_biblio(pubnumber: str, token: str) -> Dict[str, Any]:
    """
    Fetch title/abstract/assignee for one publication using OPS biblio endpoint.
    """
    try:
        url = f"https://ops.epo.org/3.2/rest-services/published-data/publication/epodoc/{pubnumber}/biblio"
        resp = httpx.get(
            url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=20.0,
        )
        if resp.status_code != 200:
            return {}

        data = resp.json()
        doc = (
            data.get("ops:world-patent-data", {})
            .get("exchange-documents", {})
            .get("exchange-document", {})
        )
        if isinstance(doc, list) and doc:
            doc = doc[0]

        biblio = (doc or {}).get("bibliographic-data", {})

        # Title (prefer EN)
        titles = biblio.get("invention-title", [])
        if isinstance(titles, dict):
            titles = [titles]
        title = ""
        for t in titles:
            if t.get("@lang") == "en" and t.get("$"):
                title = t.get("$")
                break
        if not title and titles:
            title = titles[0].get("$", "") or ""
        title = _normalize_ws(title)

        # Abstract (prefer EN)
        abstracts = (doc or {}).get("abstract", [])
        if isinstance(abstracts, dict):
            abstracts = [abstracts]
        abstract = ""
        for a in abstracts:
            if a.get("@lang") == "en":
                p = a.get("p", [])
                if isinstance(p, str):
                    abstract = p
                elif isinstance(p, list):
                    abstract = " ".join([x for x in p if isinstance(x, str)])
                elif isinstance(p, dict):
                    abstract = p.get("$", "")
                if abstract:
                    break
        abstract = _normalize_ws(abstract)

        # Assignee/applicant
        parties = biblio.get("parties", {})
        applicants = (parties.get("applicants", {}) or {}).get("applicant", [])
        if isinstance(applicants, dict):
            applicants = [applicants]

        assignee = ""
        for a in applicants:
            name = ((a.get("applicant-name", {}) or {}).get("name", {}) or {}).get("$")
            if name:
                assignee = _normalize_ws(name)
                break

        return {"title": title, "abstract": abstract, "assignee": assignee}

    except Exception as e:
        print(f"[EPO] Biblio fetch error for {pubnumber}: {e}")
        return {}


def _escape_cql_phrase(s: str) -> str:
    # escape double quotes for CQL phrase usage
    return (s or "").replace('"', '\\"')


def _build_or_candidate_cql(keywords: List[str], cpc_filter: str = None) -> str:
    limited_keywords = keywords[:4]
    parts: List[str] = []
    for kw in limited_keywords:
        kw2 = _escape_cql_phrase(kw)
        if not kw2.strip():
            continue
        parts.append(f'ti="{kw2}"')
        parts.append(f'ab="{kw2}"')
    if not parts:
        return ""
    
    keyword_query = " OR ".join(parts)
    
    # FIX: ograniči na data connectivity CPC klase
    if cpc_filter:
        return f"({keyword_query}) AND cls={cpc_filter}"
    return keyword_query



def _epo_search_page(
    token: str,
    cql: str,
    start: int,
    end: int,
) -> Tuple[List[Dict[str, Any]], Optional[int]]:
    """
    Fetch one page using OPS Range pagination.
    OPS supports pages up to 100 and a browse window up to ~2000 hits per query.
    """
    resp = httpx.get(
        EPO_SEARCH_URL,
        params={"q": cql, "Range": f"{start}-{end}"},
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=30.0,
    )

    if resp.status_code == 404:
        return [], 0

    if resp.status_code == 400:
        print(f"[EPO] 400 Bad query: {cql[:160]}")
        return [], None

    if resp.status_code == 503:
        print("[EPO] Service unavailable (503), retrying after 2s...")
        time.sleep(2)
        return [], None

    resp.raise_for_status()
    data = resp.json()

    total_hits = None
    try:
        sr = (
            data.get("ops:world-patent-data", {})
            .get("ops:biblio-search", {})
            .get("ops:search-result", {})
        )
        trc = sr.get("@total-result-count")
        if trc is not None:
            total_hits = int(trc)
    except Exception:
        total_hits = None

    return parse_epo_results(data), total_hits


def search_epo(
    keywords: List[str],
    concept_groups: List[List[str]],
    max_results: int = 2000,
    min_keyword_matches: int = 4,
    page_size: int = 100,
    enrich_limit: int = 1200,
    **kwargs,
) -> List[Dict[str, Any]]:
    
    
    
    """
    USPTO-like behavior for EPO OPS:
    1) Pull a broad candidate pool (up to max_results, capped by OPS browse window ~2000 per query).
    2) Enrich many candidates with title+abstract (biblio) to compute match score.
    3) Return only patents with >= min_keyword_matches of the provided keywords in (title+abstract).

    Notes:
    - OPS browse window per query is limited (commonly 2000), so we cap paging at 2000.
    - enrich_limit controls how many candidates we enrich (quota vs quality tradeoff).
    """
    # compatibility with older name
    if "maxresults" in kwargs and kwargs["maxresults"] is not None:
        max_results = int(kwargs["maxresults"])

    if not keywords:
        return []
    
    # FIX: debug log da vidiš što točno EPO prima
    print(f"EPO search_epo called: keywords={keywords}")
    cql = _build_or_candidate_cql(keywords)
    print(f"EPO CQL built: '{cql[:200] if cql else 'EMPTY!'}'")
    if not cql:
        print("EPO: CQL is empty — keywords possibly all empty/special chars, returning []")
        return []


    try:
        token = get_access_token()
    except RuntimeError as e:
        print(f"[EPO] Auth error: {e}")
        return []

    # Build a single broad candidate query (closest to USPTO "big pull then filter")
    cql = _build_or_candidate_cql(keywords)
    if not cql:
        return []

    page_size = max(1, int(page_size))
    page_size = min(page_size, 100)

    # OPS browse window protection
    max_results = max(1, int(max_results))
    max_results = min(max_results, 2000)

    print(f"[EPO] Candidate CQL length={len(cql)}; paging up to {max_results} results")

    candidates: List[Dict[str, Any]] = []
    seen: set = set()

    start = 1
    while len(candidates) < max_results and start <= 2000:
        end = min(start + page_size - 1, 2000)
        try:
            patents, total_hits = _epo_search_page(token, cql, start, end)
            if not patents:
                break

            for p in patents:
                pid = p.get("patentid")
                if pid and pid not in seen:
                    seen.add(pid)
                    candidates.append(p)
                    if len(candidates) >= max_results:
                        break

            print(f"[EPO] OK {len(patents)} patents (Range {start}-{end})")

            if total_hits is not None and end >= total_hits:
                break

            start += page_size
            time.sleep(0.6)

        except httpx.HTTPStatusError as e:
            print(f"[EPO] HTTP error: {e.response.status_code} {e.response.text[:200]}")
            break
        except Exception as e:
            print(f"[EPO] error: {type(e).__name__}: {e}")
            break

    print(f"[EPO] Candidate unique patents: {len(candidates)}")

    # Enrich enough candidates so we can actually compute the >=4/6 rule
    enrich_n = min(len(candidates), int(enrich_limit))
    print(f"[EPO] Enriching {enrich_n} candidates for keyword scoring")

    passed: List[Dict[str, Any]] = []
    for i, p in enumerate(candidates):
        if i < enrich_n:
            biblio = fetch_biblio(p["patentid"], token)
            if biblio:
                p["patenttitle"] = biblio.get("title", "") or p.get("patenttitle", "")
                p["patentabstract"] = biblio.get("abstract", "") or p.get("patentabstract", "")
                if biblio.get("assignee"):
                    p["assignees"] = [{"assignee_organization": biblio["assignee"]}]

            # score using title+abstract (USPTO-like fields)
            score = _keyword_match_count(p.get("patenttitle", ""), p.get("patentabstract", ""), keywords)
            p["keyword_match_count"] = score

            if score >= min_keyword_matches:
                passed.append(p)

            time.sleep(0.35)  # quota-friendly
        else:
            # if not enriched, we cannot reliably score; skip
            pass

    # Sort: higher match score first, then newest date
    def _sort_key(x: Dict[str, Any]) -> Tuple[int, str]:
        return (int(x.get("keyword_match_count", 0)), x.get("patentdate") or "")

    passed.sort(key=_sort_key, reverse=True)

    print(f"[EPO] Passed (>= {min_keyword_matches} keywords): {len(passed)}")
    return passed

