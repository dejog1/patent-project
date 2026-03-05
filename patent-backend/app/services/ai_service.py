import os
import json
from typing import List, Dict, Any
import anthropic
from dotenv import load_dotenv

load_dotenv()


def _get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set in .env file!")
    return anthropic.Anthropic(api_key=api_key)


# ---------------------------------------------------------------------------
# Automotive CPC reference za AI prompt
# ---------------------------------------------------------------------------

_AUTOMOTIVE_CPC_REFERENCE = """
AUTOMOTIVE DATA CONNECTIVITY CPC CLASSES (use these for cpc_classes field):

Physical Connectors (H01R):
  H01R13/62  - automotive connectors (general)
  H01R13/6205 - automotive multi-pin connectors
  H01R13/6275 - sealed/waterproof automotive connectors
  H01R13/6294 - EV charging connectors
  H01R24/64  - high-speed differential pair connectors

Network Protocols (H04L, B60R):
  H04L12/40  - CAN bus (Controller Area Network)
  H04L12/4035 - CAN FD
  H04L12/4604 - Automotive Ethernet (100BASE-T1)
  H04L12/42  - LIN bus
  H04L12/419 - FlexRay
  B60R16/023 - vehicle on-board data bus
  B60R16/0231 - vehicle data bus networks

V2X & Wireless (H04W, G08G):
  H04W4/40  - automotive wireless services
  H04W4/44  - V2X protocols
  H04W4/46  - fleet/telematics
  G08G1/0967 - V2V communication

Diagnostics (G07C, B60W):
  G07C5/008 - vehicle data recording
  G07C5/0841 - OBD connectivity

EV Charging (B60L):
  B60L53/14 - EV charging connectors
  B60L53/16 - charging communication protocols
"""


def extract_search_keywords(description: str) -> Dict[str, Any]:
    """
    Ekstraktira ključne riječi, concept grupe i CPC klase iz opisa izuma.
    Prompt je optimiziran za automotive data connectivity domenu.
    """
    client = _get_client()

    prompt = f"""You are a patent search expert specializing in AUTOMOTIVE DATA CONNECTIVITY.
This includes: vehicle connectors, CAN/LIN/Ethernet bus systems, V2X communication, 
EV charging connectors, OBD diagnostics, telematics, and automotive wireless systems.

INVENTION IDEA:
{description}

Your task: generate search terms that will ACTUALLY MATCH text in USPTO and EPO patent titles and abstracts.

DOMAIN CONTEXT — Automotive data connectivity:
{_AUTOMOTIVE_CPC_REFERENCE}

CRITICAL RULES:
1. SHORT keywords only — max 3 words each.
2. Use real automotive patent vocabulary (e.g. "CAN bus", "wire harness", "mating connector", 
   "crimp terminal", "LVDS", "100BASE-T1", "OBD-II", "ISO 15118").
3. concept_groups: sets of terms that ALL appear together in a relevant patent (AND logic).
4. Extract ALL key technical concepts — do not focus on just one word.
5. core_features: every distinct technical aspect of the invention (aim for 5-7 features).
6. cpc_classes: choose ONLY from the automotive CPC classes listed above. 
   Pick the 4-6 most specific classes that match the invention.

Return ONLY valid JSON (no markdown, no comments):
{{
  "keywords": ["term1", "term2", "term3", "term4", "term5", "term6"],
  "concept_groups": [
    ["term1", "term2", "term3"],
    ["termA", "termB", "termC"],
    ["termX", "termY"]
  ],
  "cpc_classes": ["H01R13/62", "H04L12/40", "B60R16/023"],
  "search_summary": "1-2 sentences describing the core patentable automotive invention",
  "core_features": ["feature1", "feature2", "feature3", "feature4", "feature5"]
}}

For concept_groups, each group should combine DIFFERENT aspects of the invention 
so searches cover all dimensions (physical, protocol, wireless, etc.)."""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    text = msg.content[0].text.strip()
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
        data = json.loads(text)
        data["keywords"] = [kw for kw in data.get("keywords", []) if len(kw.split()) <= 3][:6]
        return data
    except json.JSONDecodeError:
        words = description.split()
        return {
            "keywords": words[:6],
            "concept_groups": [words[:3], words[3:6]],
            "cpc_classes": ["H01R13/62", "H04L12/40", "B60R16/023"],
            "search_summary": description[:200],
            "core_features": words[:6],
        }


def analyze_similarity(description: str, patents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    AI analiza sličnosti patenata s opisom izuma.
    Fokusira se na automotive data connectivity domenu.
    Threshold: patent mora pokriti min. 60% core features.
    """
    if not patents:
        return []

    client = _get_client()

    patents_for_ai = []
    for i, p in enumerate(patents[:40]):
        assignees = p.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization", "N/A") if assignees else "N/A"
        source = p.get("source", "USPTO")
        patents_for_ai.append({
            "index": i,
            "source": source,
            "title": (p.get("patent_title", "") or "")[:250],  # title je primarni signal
            "abstract": (p.get("patent_abstract", "") or "")[:600],  # Google Patents = kratki snippet
            "date": p.get("patent_date", ""),
            "assignee": assignee,
        })

    prompt = f"""You are a patent similarity expert specializing in AUTOMOTIVE DATA CONNECTIVITY.
Domain covers: vehicle connectors (H01R), CAN/LIN/Ethernet bus (H04L, B60R),
V2X communication (H04W), EV charging connectors (B60L), OBD diagnostics (G07C).

USER INVENTION:
{description}

IMPORTANT: Patent abstracts below may be SHORT SNIPPETS (1-3 sentences from Google Patents),
not full abstracts. Use the TITLE as the primary signal. Do not penalize a patent for a short
abstract — if the title clearly matches the invention domain, that counts.

STEP 1 — Extract core features (aim for 4-5, not more):
List the most important distinct technical aspects. Keep features broad enough
to match what a title alone could confirm.

STEP 2 — Score each patent:
similarity = (matched_features / total_features) * 100

SCORING RULES:
- Title alone can confirm a feature if it clearly implies it
- Short or missing abstract is NOT grounds for rejection
- Minimum threshold: patent must match at least 2 out of the core features
- Be INCLUSIVE — it is better to include borderline patents than miss relevant ones

PATENTS TO ANALYZE:
{json.dumps(patents_for_ai, ensure_ascii=False, indent=2)}

Return ONLY a JSON list. Include patents that meet the 40% feature threshold:
[
  {{
    "index": 0,
    "similarity_percent": 75,
    "total_features": 5,
    "matched_count": 3,
    "matched_features": ["feature1", "feature2", "feature3"],
    "missing_features": ["feature4", "feature5"],
    "explanation": "2-3 sentences explaining why this is genuinely similar in automotive context",
    "overlapping_features": ["specific technical overlap 1", "overlap 2"],
    "differences": ["specific difference 1", "difference 2"]
  }}
]

If truly no patents are related to the invention domain, return: []"""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=8096,
        messages=[{"role": "user", "content": prompt}]
    )

    text = msg.content[0].text.strip()
    print(f"[AI DEBUG] Raw response (first 300 chars): {text[:300]}")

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
        print(f"[AI DEBUG] Parsed {len(results)} results before filter")
    except json.JSONDecodeError as e:
        print(f"[AI DEBUG] JSON parse error: {e} | text: {text[:200]}")
        return []

    enriched = []
    for r in results:
        total = r.get("total_features", 1)
        matched = r.get("matched_count", 0)
        sim = r.get("similarity_percent", 0)
        min_required = min(2, total)
        print(f"[AI DEBUG] idx={r.get('index')} sim={sim}% matched={matched}/{total} min={min_required}")
        if matched < min_required:
            print(f"[FILTER] Rejected idx={r.get('index')} — {matched}/{total} features ({min_required} required)")
            continue
        if sim < 40:
            print(f"[FILTER] Rejected idx={r.get('index')} — {sim}% < 40% threshold")
            continue
        idx = r.get("index", -1)
        r["original"] = patents[idx] if isinstance(idx, int) and 0 <= idx < len(patents) else {}
        enriched.append(r)

    enriched.sort(key=lambda x: x.get("similarity_percent", 0), reverse=True)
    return enriched