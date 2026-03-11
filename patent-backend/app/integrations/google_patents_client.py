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
from concurrent.futures import ThreadPoolExecutor, as_completed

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
    Google Patents query strategija:

    STARO: (word1 word2 word3) (CPC1 OR CPC2 OR ...)
    → Google Patents ignorira keyword dio, vraća sve po CPC-u → generički stari rezultati

    NOVO: "specific phrase1" "specific phrase2" (CPC_toplevel OR ...) after:2010
    → quoted phrases su PRIMARNI signal — Google Patents ih tretira kao phrase match
    → top-level CPC (H01R, H04L...) je sekundarni domain filter (ne specifičan subgroup)
    → after:2010 eliminira zastarjele patente iz doba prije IoT/wireless/encryption

    Google Patents podržava:
    - "quoted phrase" — exact phrase match (najjači relevantnosti signal)
    - (A OR B OR C)   — boolean OR za CPC grupe
    - after:YYYY      — datum filtar
    """
    _STOPWORDS = {
        "with", "and", "for", "the", "from", "that", "this", "into",
        "over", "high", "data", "speed", "based", "type", "system",
        "secure", "link", "integration", "integrated",
    }
    _DOMAIN_COMMON = {
        "connector", "vehicle", "signal", "circuit", "device",
        "module", "method", "apparatus", "assembly", "wireless",
        "automotive", "transfer", "sensor", "interface", "network",
        "communication", "transmission", "connection", "protocol",
    }

    # Odaberi 2 najspecifičnija multi-word keyworoda za quoted phrase search
    # Specifičnost = barem jedna riječ nije u DOMAIN_COMMON ni STOPWORDS
    specific_phrases: List[str] = []
    for kw in keywords:
        words = kw.strip().split()
        if len(words) < 2:
            continue
        has_specific = any(
            w.lower() not in _DOMAIN_COMMON and
            w.lower() not in _STOPWORDS and
            len(w) > 3
            for w in words
        )
        if has_specific:
            specific_phrases.append(kw)

    quoted_parts = [f'"{ph}"' for ph in specific_phrases[:2]]

    # Ako imamo 2 fraze, spoji ih s OR da dobijemo više rezultata
    # AND (defaultno) vraća samo patente koji sadrže OBE fraze → premalo rezultata
    # OR vraća patente koji sadrže BAREM JEDNU frazu → više relevantnih rezultata
    if len(quoted_parts) == 2:
        keyword_expr = f'({quoted_parts[0]} OR {quoted_parts[1]})'
    elif quoted_parts:
        keyword_expr = quoted_parts[0]
    else:
        keyword_expr = ""

    # Fallback: ako nema specifičnih fraza, uzmi najdistinktivnije pojedinačne riječi
    if not keyword_expr:
        individual: List[str] = []
        seen: set = set()
        for kw in keywords:
            for w in kw.strip().split():
                if (len(w) > 4 and
                    w.lower() not in _STOPWORDS and
                    w.lower() not in _DOMAIN_COMMON and
                    w.lower() not in seen):
                    seen.add(w.lower())
                    individual.append(w)
        individual.sort(key=lambda w: -len(w))
        words = [f'"{w}"' for w in individual[:3]]
        keyword_expr = f'({" OR ".join(words)})' if len(words) > 1 else (words[0] if words else f'"{keywords[0]}"')

    # Top-level CPC (4 znaka) — širi domain filter
    # Specifičan subgroup (H01R13/62) eliminira previše relevantnih patenata
    top_level_cpc: List[str] = []
    seen_cpc: set = set()
    for code in cpc_classes:
        tl = code[:4]
        if tl not in seen_cpc:
            seen_cpc.add(tl)
            top_level_cpc.append(tl)

    cpc_part = f'({" OR ".join(top_level_cpc[:3])})' if top_level_cpc else ""

    parts = [keyword_expr]
    if cpc_part:
        parts.append(cpc_part)
    parts.append("after:2010")

    return " ".join(parts)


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


def _build_phrase_expr(primary: str, variants: List[str], max_total: int = 4) -> str:
    """
    Gradi OR izraz od primarne fraze i njezinih varijanti.
    Max max_total fraza da query ostane kratak.
    Primjer: ("IoT sensor" OR "M2M device" OR "sensor node")
    """
    all_phrases = [primary] + variants
    quoted = [f'"{p}"' for p in all_phrases[:max_total]]
    if len(quoted) == 1:
        return quoted[0]
    return f'({" OR ".join(quoted)})'


def _build_multi_queries(
    keywords: List[str],
    cpc_classes: List[str],
    keyword_variants: Dict[str, List[str]] = {},
) -> List[tuple]:
    """
    Gradi 5 targeted querija koji pokrivaju različite dimenzije izuma.

    Koristi keyword_variants koje je AI dinamički generirao za svaki opis —
    bez ijedne hardkodirane fraze. Svaki keyword dobiva svoje sinonime/varijante
    pa queriji pokrivaju sve načine na koje patentni autori mogu opisati isti koncept.

    keyword_variants primjer:
      "IoT sensor" → ["M2M device", "sensor node", "remote sensor"]
      "AES encryption" → ["symmetric encryption", "symmetric key", "cryptographic security"]
    """
    # Top-level CPC iz AI klasa
    top_cpc: List[str] = []
    seen_cpc: set = set()
    for code in cpc_classes:
        tl = code[:4]
        if tl not in seen_cpc:
            seen_cpc.add(tl)
            top_cpc.append(tl)
    cpc3 = f'({" OR ".join(top_cpc[:3])})' if top_cpc else "(H01R OR H04L OR H04W)"
    cpc_wireless = f'({" OR ".join([c for c in top_cpc if c in ["H01R","H04W"]][:3]) or "H01R OR H04W"})'
    cpc_security = f'({" OR ".join([c for c in top_cpc if c in ["H04L","H04W","H01R"]][:3]) or "H04L OR H04W"})'
    cpc_auto     = f'({" OR ".join([c for c in top_cpc if c in ["B60R","H04W","H04L","G07C"]][:3]) or "B60R OR H04W"})'

    def variants_for(kw: str) -> List[str]:
        return keyword_variants.get(kw, [])

    # Kategoriziraj keywordove po dimenziji
    def kws_matching(terms: List[str]) -> List[str]:
        return [kw for kw in keywords if any(t in kw.lower() for t in terms)]

    connector_kws  = kws_matching(["connector", "interface", "plug", "socket", "coupling", "port"])
    wireless_kws   = kws_matching(["wireless", "radio", "rf", "bluetooth", "wifi", "zigbee", "cellular"])
    encrypt_kws    = kws_matching(["encrypt", "aes", "cipher", "cryptograph", "secure", "security", "key"])
    iot_kws        = kws_matching(["iot", "sensor", "telematics", "gateway", "cloud", "m2m", "node"])
    auto_kws       = kws_matching(["automotive", "vehicle", "car", "obd", "can bus", "v2x", "fleet"])
    highspeed_kws  = kws_matching(["high-speed", "high speed", "fast", "gbps", "mbps", "bandwidth", "throughput"])

    # Fallback ako kategorija prazna — uzmi prvi keyword s variantama
    def best_phrase(category_kws: List[str], fallback_idx: int = 0) -> str:
        if category_kws:
            kw = category_kws[0]
            return _build_phrase_expr(kw, variants_for(kw))
        # Fallback na keyword po indexu s variantama
        if keywords:
            kw = keywords[min(fallback_idx, len(keywords) - 1)]
            return _build_phrase_expr(kw, variants_for(kw))
        return '"data connector"'

    queries: List[tuple] = []

    # --- Dimenzija 1: Fizički konektor + wireless ---
    ph1a = best_phrase(connector_kws, 0)
    ph1b = best_phrase(wireless_kws,  1)
    queries.append(("connector_wireless",
        f'({ph1a} OR {ph1b}) {cpc_wireless} after:2010'))

    # --- Dimenzija 2: Enkripcija / sigurnost ---
    ph2 = best_phrase(encrypt_kws, 2)
    queries.append(("encryption",
        f'{ph2} {cpc_security} after:2010'))

    # --- Dimenzija 3: IoT / sensor connectivity ---
    ph3 = best_phrase(iot_kws, 3)
    queries.append(("iot_sensors",
        f'{ph3} {cpc3} after:2012'))

    # --- Dimenzija 4: Automotive / vehicle ---
    ph4 = best_phrase(auto_kws, 4)
    queries.append(("automotive",
        f'{ph4} {cpc_auto} after:2010'))

    # --- Dimenzija 5: High-speed + security kombinacija ---
    ph5a = best_phrase(highspeed_kws, 5)
    ph5b = best_phrase(encrypt_kws,   2)
    queries.append(("highspeed_secure",
        f'({ph5a} OR {ph5b}) {cpc3} after:2010'))

    for label, q in queries:
        print(f"[GooglePatents] Query [{label}]: {q[:120]}")

    return queries


def _fetch_single_query(api_key: str, query: str, label: str) -> List[Dict[str, Any]]:
    """Izvršava 3 stranice Google Patents API poziva i vraća normalizirane rezultate."""
    all_results: List[Dict[str, Any]] = []

    for page in range(1, 3):  # stranice 1 i 2 (2 × 100 = 200 po queriju)
        params = {
            "engine": "google_patents",
            "q": query,
            "api_key": api_key,
            "num": 100,
            "page": page,
            "patents": "true",
            "scholar": "false",
        }
        try:
            resp = httpx.get(SERPAPI_URL, params=params, timeout=30.0)
            if resp.status_code == 401:
                raise RuntimeError("SERPAPI_KEY je nevažeći!")
            if resp.status_code == 429:
                print(f"[GooglePatents:{label}] Rate limit stranica {page} — čekam 5s...")
                time.sleep(5)
                break
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                print(f"[GooglePatents:{label}] API error: {data['error']}")
                break
            organic = data.get("organic_results", [])
            if not organic:
                break  # nema više rezultata
            batch = [_normalize_result(r) for r in organic if not r.get("is_scholar", False)]
            all_results.extend(batch)
            print(f"[GooglePatents:{label}] str.{page}: {len(batch)} patenata | ukupno: {len(all_results)}")
            if len(batch) < 100:
                break  # zadnja stranica
            time.sleep(0.2)  # kratka pauza između stranica
        except httpx.TimeoutException:
            print(f"[GooglePatents:{label}] Timeout stranica {page}")
            break
        except Exception as e:
            print(f"[GooglePatents:{label}] Greška: {type(e).__name__}: {e}")
            break

    return all_results


def search_google_patents_comprehensive(
    keywords: List[str],
    cpc_classes: List[str],
    keyword_variants: Dict[str, List[str]] = {},
    search_queries: List[Dict[str, str]] = [],
) -> List[Dict[str, Any]]:
    """
    Sveobuhvatna pretraga — koristi querije koje je AI generirao za konkretni opis.
    Svaki query = 3 stranice × 100 = 300 patenata. 5 querija = do 1500 kandidata.
    Nema hardkodiranih dimenzija — AI odlučuje što je relevantno za svaki izum.
    """
    api_key = _get_api_key()

    # Ako AI nije vratio querije (fallback) — generiraj bazični query iz keywordova
    if not search_queries and keywords:
        variants = keyword_variants
        fallback_queries = []
        for i, kw in enumerate(keywords[:5]):
            kw_variants = variants.get(kw, [])
            phrases = [f'"{kw}"'] + [f'"{v}"' for v in kw_variants[:2]]
            expr = f'({" OR ".join(phrases)})' if len(phrases) > 1 else phrases[0]
            top_cpc = list(dict.fromkeys([c[:4] for c in cpc_classes]))
            cpc_expr = f'({" OR ".join(top_cpc[:3])})' if top_cpc else ""
            q = f'{expr} {cpc_expr}'.strip()
            fallback_queries.append({"label": f"dim_{i+1}", "query": q})
        search_queries = fallback_queries
        print(f"[GooglePatents] Koristim fallback querije ({len(search_queries)})")

    all_results: List[Dict[str, Any]] = []
    seen_ids: set = set()

    results_per_query: Dict[str, List[Dict[str, Any]]] = {}

    # Svih 5 querija paralelno — ~20s umjesto ~100s
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(_fetch_single_query, api_key, sq["query"], sq.get("label", f"q{i}")): sq
            for i, sq in enumerate(search_queries) if sq.get("query")
        }
        for future in as_completed(futures):
            sq = futures[future]
            label = sq.get("label", "query")
            try:
                batch = future.result()
                results_per_query[label] = batch
                print(f"[GooglePatents] '{label}': {len(batch)} patenata")
            except Exception as e:
                print(f"[GooglePatents] '{label}' greška: {e}")
                results_per_query[label] = []

    # Deduplikacija u originalnom redoslijedu querija
    for sq in search_queries:
        label = sq.get("label", "query")
        batch = results_per_query.get(label, [])
        added = 0
        for p in batch:
            pid = p.get("patent_id") or p.get("publication_number") or p.get("patent_title", "")
            if pid and pid not in seen_ids:
                seen_ids.add(pid)
                all_results.append(p)
                added += 1
        print(f"[GooglePatents] After '{label}': +{added} new, total={len(all_results)}")

    print(f"[GooglePatents] Ukupno unique patenata: {len(all_results)}")
    return all_results

def search_google_patents_multi_page(
    keywords: List[str],
    cpc_classes: List[str],
    keyword_variants: Dict[str, List[str]] = {},
    search_queries: List[Dict[str, str]] = [],
    max_results: int = 100,
) -> List[Dict[str, Any]]:
    """Zadržano radi kompatibilnosti."""
    return search_google_patents_comprehensive(
        keywords, cpc_classes, keyword_variants, search_queries
    )