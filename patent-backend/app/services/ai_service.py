import os
import json
from typing import List, Dict, Any
import anthropic
from dotenv import load_dotenv

load_dotenv()


def _get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY nije postavljen u .env datoteci!")
    return anthropic.Anthropic(api_key=api_key)


def extract_search_keywords(description: str) -> Dict[str, Any]:
    """
    Koristi Claude AI da iz korisnikovog opisa izvuče:
    - ključne tehničke pojmove (za USPTO pretragu)
    - relevantne CPC klase
    - sažetak što tražimo
    """
    client = _get_client()

    prompt = f"""Analiziraj opis konektora/rješenja za data connectivity i ekstrahiraj podatke za pretragu USPTO baze patenata.

OPIS IDEJE:
{description}

Vrati SAMO JSON (bez ikakvih komentara ili markdown blokova):
{{
  "keywords": ["5-8 tehničkih pojmova na engleskom, specifičnih za opis"],
  "cpc_classes": ["2-4 CPC koda, npr. H04L29, G06F13, H01R, H04W"],
  "search_summary": "1-2 rečenice što tražimo u bazi patenata",
  "technical_features": ["3-5 ključnih tehničkih karakteristika ideje"]
}}

Fokusiraj se na data connectivity, konektore, protokole, sučelja, prijenos podataka."""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    text = msg.content[0].text.strip()
    # Očisti eventualne backticks
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                text = part
                break

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "keywords": description.split()[:8],
            "cpc_classes": ["H04L", "G06F13"],
            "search_summary": description[:200],
            "technical_features": []
        }


def analyze_similarity(description: str, patents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Koristi Claude AI da analizira sličnost između korisnikove ideje
    i svakog pronađenog patenta. Vraća listu s ocjenama (0-100%) i objašnjenjima.
    """
    if not patents:
        return []

    client = _get_client()

    patents_for_ai = []
    for i, p in enumerate(patents[:15]):
        assignees = p.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization", "N/A") if assignees else "N/A"
        patents_for_ai.append({
            "index": i,
            "naslov": (p.get("patent_title", "") or "")[:150],
            "abstrakt": (p.get("patent_abstract", "") or "")[:500],
            "datum": p.get("patent_date", ""),
            "vlasnik": assignee
        })

    prompt = f"""Analiziraj sličnost između korisnikove ideje i pronađenih patenata iz USPTO baze.

IDEJA KORISNIKA:
{description}

PRONAĐENI PATENTI:
{json.dumps(patents_for_ai, ensure_ascii=False, indent=2)}

Za svaki patent ocijeni sličnost i objasni razloge.

Vrati SAMO JSON listu (bez komentara). Koristi tocno isti "index" broj kao u listi iznad:
[
  {{
    "index": 0,
    "similarity_percent": 85,
    "similarity_level": "VISOKA",
    "explanation": "Objasnjenje slicnosti (2-3 recenice na hrvatskom)",
    "overlapping_features": ["preklapajuca karakteristika 1", "karakteristika 2"],
    "differences": ["razlika 1", "razlika 2"]
  }}
]

Razine: VISOKA (>= 70%), SREDNJA (40-69%), NISKA (< 40%)
Ukljuci samo patente s >= 30% slicnosti.
Sortiraj od najvece prema najmanjoj slicnosti."""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )

    text = msg.content[0].text.strip()
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("["):
                text = part
                break

    try:
        results = json.loads(text)
    except json.JSONDecodeError:
        return []

    # Spoji s originalnim podacima po indexu
    enriched = []
    for r in results:
        idx = r.get("index", -1)
        if isinstance(idx, int) and 0 <= idx < len(patents):
            original = patents[idx]
        else:
            original = {}
        r["original"] = original
        enriched.append(r)

    return enriched