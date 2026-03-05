"""
google_patents_client.py

Zamjenjuje USPTO + EPO klijente. Jedan API poziv vraća title, abstract (snippet),
PDF link, bazu, assignee i datum — bez enrichmenta, OAuth tokena ni CQL parsiranja.

Koristi SerpApi Google Patents API:
  https://serpapi.com/google-patents-api

Potrebna env varijabla: SERPAPI_KEY
"""

import os
import time
from typing import List, Dict, Any

import httpx
from dotenv import load_dotenv

load_dotenv()

SERPAPI_URL = "https://serpapi.com/search.json"

# Mapa prefiks patent_id → naziv baze i link format
_DATABASE_MAP: Dict[str, str] = {
    "US": "USPTO",
    "EP": "EPO",
    "WO": "WIPO",
    "DE": "DPMA",
    "JP": "JPO",
    "CN": "CNIPA",
    "KR": "KIPO",
    "AU": "IP Australia",
    "CA": "CIPO",
    "GB": "IPO (UK)",
    "FR": "INPI",
    "NL": "RVO",
    "SE": "PRV",
    "IT": "UIBM",
    "ES": "OEPM",
    "RU": "Rospatent",
}


def _get_api_key() -> str:
    key = os.getenv("SERPAPI_KEY")
    if not key:
        raise RuntimeError("SERPAPI_KEY is not set in .env file!")
    return key


def _detect_database(patent_id: str) -> str:
    """
    Iz patent_id formata 'patent/US12345B2/en' izvuče prefix i mapira na naziv baze.
    """
    # patent_id: 'patent/US12345B2/en' ili 'patent/EP1234567A1/en'
    try:
        pub_no = patent_id.split("/")[1]  # npr. US12345B2
        prefix = "".join(c for c in pub_no if c.isalpha())[:2].upper()
        return _DATABASE_MAP.get(prefix, f"Patent Office ({prefix})")
    except (IndexError, AttributeError):
        return "Unknown"


def _build_query(keywords: List[str], cpc_classes: List[str]) -> str:
    """
    Google Patents query sintaksa:
      (keyword1 automotive connector encryption) AND (CPC1 OR CPC2 OR ...)

    Keywords se spajaju u jedan izraz — Google Patents koristi full-text search,
    ne treba CQL ni escapiranje. CPC klase se dodaju direktno u query.

    Koristimo top-level CPC (H01R, H04L...) za širu pokrivenost.
    Specifičnije klase (H01R13/62) za uži, relevantniji skup.
    """
    # Uzmi top 4 najspecifičnija keyworoda za keyword dio querija
    _STOPWORDS = {
        "with", "and", "for", "the", "from", "that", "this", "into",
        "over", "high", "data", "speed", "based", "type", "system",
        "secure", "link", "integration", "integrated",
    }
    kw_words: List[str] = []
    seen: set = set()
    for kw in keywords:
        for w in kw.strip().split():
            if len(w) > 3 and w.lower() not in _STOPWORDS and w.lower() not in seen:
                seen.add(w.lower())
                kw_words.append(w)

    # Max 5 najspecifičnijih keywordova
    kw_part = " ".join(kw_words[:5]) if kw_words else " ".join(keywords[:3])

    # CPC dio — max 6 klasa da query ostane kratak
    cpc_part = " OR ".join(cpc_classes[:6]) if cpc_classes else "H01R OR H04L OR B60R"

    return f"({kw_part}) ({cpc_part})"


def _normalize_result(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalizira SerpApi Google Patents result u unified format koji
    ostali servisi očekuju (kompatibilan s USPTO formatom).
    """
    patent_id = raw.get("patent_id", "")  # npr. "patent/US12345B2/en"
    pub_number = raw.get("publication_number", "")
    database = _detect_database(patent_id)
    pdf_url = raw.get("pdf", "")  # direktan link na PDF (patentimages.storage.googleapis.com)

    # Fallback PDF link ako SerpApi ne vrati direktan
    if not pdf_url and pub_number:
        pdf_url = f"https://patents.google.com/patent/{pub_number}"

    patent_link = raw.get("patent_link", f"https://patents.google.com/patent/{pub_number}/en")

    assignees_list = []
    if raw.get("assignee"):
        assignees_list = [{"assignee_organization": raw["assignee"]}]

    return {
        # Polja koja AI analiza i search_service.py očekuju
        "patent_id": pub_number or patent_id,
        "patent_title": raw.get("title", ""),
        "patent_abstract": raw.get("snippet", ""),  # Google Patents vraća snippet kao abstract proxy
        "patent_date": raw.get("publication_date", "") or raw.get("grant_date", ""),
        "assignees": assignees_list,
        "source": database,           # npr. "USPTO", "EPO", "WIPO"
        "jurisdiction": database,
        # Dodatna polja specifična za Google Patents
        "pdf_url": pdf_url,           # direktan PDF link
        "patent_link": patent_link,   # Google Patents stranica
        "publication_number": pub_number,
        "filing_date": raw.get("filing_date", ""),
        "priority_date": raw.get("priority_date", ""),
        "inventor": raw.get("inventor", ""),
        "cpc": raw.get("cpc", ""),
    }


def search_google_patents(
    keywords: List[str],
    cpc_classes: List[str],
    max_results: int = 100,
    page: int = 1,
) -> List[Dict[str, Any]]:
    """
    Jedan API poziv koji vraća do max_results patenata iz svih baza.

    Google Patents pokriva: USPTO, EPO, WIPO, DPMA, JPO, CNIPA i 90+ ureda.
    Svaki rezultat odmah sadrži title, snippet(abstract), pdf, datum, assignee.
    Nema enrichmenta, nema biblio fetcha, nema CQL-a.

    Args:
        keywords:    Lista ključnih riječi ekstraktirana od AI
        cpc_classes: Lista CPC klasa (npr. ['H01R13/62', 'H04W4/40'])
        max_results: Max broj patenata (10-100 po pozivu, SerpApi limit)
        page:        Stranica rezultata (za paginaciju)

    Returns:
        Lista normaliziranih patenata u unified formatu.
    """
    api_key = _get_api_key()
    query = _build_query(keywords, cpc_classes)

    print(f"[GooglePatents] Query: {query}")

    params = {
        "engine": "google_patents",
        "q": query,
        "api_key": api_key,
        "num": min(max_results, 100),  # SerpApi max = 100 po stranici
        "page": page,
        "sort": "relevance",           # relevance | new | old
        "patents": "true",             # samo patenti, bez Google Scholar
        "scholar": "false",
    }

    try:
        resp = httpx.get(SERPAPI_URL, params=params, timeout=30.0)

        if resp.status_code == 401:
            raise RuntimeError("SERPAPI_KEY je nevažeći!")

        if resp.status_code == 429:
            print("[GooglePatents] Rate limit — čekam 5s...")
            time.sleep(5)
            return []

        resp.raise_for_status()
        data = resp.json()

        # Provjeri greške u responsu
        if "error" in data:
            print(f"[GooglePatents] API error: {data['error']}")
            return []

        organic = data.get("organic_results", [])

        # Filtriraj samo prave patente (ne Google Scholar rezultate)
        patents_only = [r for r in organic if not r.get("is_scholar", False)]

        results = [_normalize_result(r) for r in patents_only]
        print(f"[GooglePatents] {len(results)} patenata (stranica {page})")
        return results

    except httpx.TimeoutException:
        print("[GooglePatents] Timeout — preskačem")
        return []
    except httpx.HTTPStatusError as e:
        print(f"[GooglePatents] HTTP {e.response.status_code}: {e.response.text[:200]}")
        return []
    except Exception as e:
        print(f"[GooglePatents] Greška: {type(e).__name__}: {e}")
        return []


def search_google_patents_multi_page(
    keywords: List[str],
    cpc_classes: List[str],
    max_results: int = 100,
) -> List[Dict[str, Any]]:
    """
    Dohvaća više stranica rezultata ako je max_results > 100.
    SerpApi free tier: 250 pretraga/mj — svaka stranica = 1 pretraga.
    Preporučeno: max_results=100 (1 API poziv) za free tier.
    """
    all_results: List[Dict[str, Any]] = []
    page = 1

    while len(all_results) < max_results:
        batch = search_google_patents(keywords, cpc_classes, max_results=100, page=page)
        if not batch:
            break
        all_results.extend(batch)
        if len(batch) < 100:  # zadnja stranica
            break
        page += 1
        time.sleep(0.5)  # kratka pauza između stranica

    return all_results[:max_results]