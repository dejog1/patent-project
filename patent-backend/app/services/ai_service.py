import os
import json
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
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
# Data Connectivity CPC referenca — daje AI kontekst za točan odabir klasa
# ---------------------------------------------------------------------------

_DATA_CONNECTIVITY_CPC = """
RELEVANT CPC CLASSES FOR DATA CONNECTIVITY INVENTIONS:

Physical Connectors (H01R):
  H01R13/62   - electrical connectors (general)
  H01R13/6275 - sealed/waterproof connectors
  H01R13/6294 - EV/charging connectors
  H01R24/64   - high-speed differential pair connectors

Wired Protocols (H04L, B60R):
  H04L12/40   - CAN bus
  H04L12/4604 - Automotive Ethernet (100BASE-T1)
  H04L12/42   - LIN bus
  H04L12/419  - FlexRay
  H04L9/00    - cryptography / encryption
  H04L9/08    - key management
  B60R16/023  - vehicle on-board data bus

Wireless / IoT (H04W, H04B):
  H04W4/40    - automotive wireless
  H04W4/44    - V2X protocols
  H04W4/46    - fleet / telematics
  H04W12/00   - wireless security
  H04B1/00    - RF transmission

Diagnostics / Telematics (G07C, B60W):
  G07C5/008   - vehicle data recording
  G07C5/0841  - OBD connectivity
  B60W50/00   - vehicle control systems

EV / Charging (B60L):
  B60L53/14   - EV charging connectors
  B60L53/16   - charging communication protocols

IoT / Cloud (G06F, H04L):
  G06F13/00   - data bus / interconnection
  H04L67/00   - cloud / server communication
  H04L69/00   - protocol architecture
"""


def extract_search_keywords(description: str) -> Dict[str, Any]:
    """
    Ekstraktira ključne riječi i generira 5 Google Patents search querija
    za data connectivity domenu.
    """
    client = _get_client()

    # Primjer querija BEZ escaped navodnika unutar stringa — to zbunjuje AI
    query_example = '("keyword from description" OR "synonym1" OR "synonym2") (CPC1 OR CPC2) after:2010'

    prompt = f"""You are a patent search expert specializing in DATA CONNECTIVITY.
Analyze the invention description and return JSON with search queries.

INVENTION DESCRIPTION:
{description}

DATA CONNECTIVITY CPC REFERENCE:
{_DATA_CONNECTIVITY_CPC}

Return ONLY a valid JSON object. No explanation, no markdown, just the JSON.

The JSON must have exactly this structure:
{{
  "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
  "keyword_variants": {{
    "keyword1": ["synonym1", "synonym2", "synonym3"],
    "keyword2": ["synonym1", "synonym2", "synonym3"],
    "keyword3": ["synonym1", "synonym2", "synonym3"],
    "keyword4": ["synonym1", "synonym2", "synonym3"],
    "keyword5": ["synonym1", "synonym2", "synonym3"]
  }},
  "cpc_classes": ["CPC_CLASS_1", "CPC_CLASS_2", "CPC_CLASS_3"],
  "search_queries": [
    {{"label": "core-concept",  "query": "QUERY_1: the main technical concept — use real patent terms, not marketing phrases"}},
    {{"label": "key-feature",   "query": "QUERY_2: the most distinctive technical feature — synonyms and variants"}},
    {{"label": "performance",   "query": "QUERY_3: performance dimension — speed, capacity, efficiency, data rate"}},
    {{"label": "application",   "query": "QUERY_4: application context — industrial, automotive, medical, IoT, etc."}},
    {{"label": "combination",   "query": "QUERY_5: combine the primary concept with its most distinctive feature"}}
  ],
  "search_summary": "One sentence describing the invention.",
  "core_features": ["feature1", "feature2", "feature3", "feature4", "feature5"]
}}

RULES for QUERY_STRING values:
- Use real patent terminology — terms that actually appear in patent titles and abstracts
- AVOID marketing terms or invented compound phrases that don't exist in patents:
  BAD: "wireless connector" (doesn't exist), "IoT connector" (too rare), "cloud connector" (too vague)
  GOOD: "wireless transceiver", "RF module", "IoT gateway", "sensor interface", "Bluetooth module"
- Each query covers a different dimension of the invention
- Use quoted phrases for exact matching
- Example of a valid query: {query_example}
- Use ONLY top-level CPC codes (e.g. H01R, H04L, H04W) — never subclasses like H01R13/62 — subclasses return too few results
- Always use after:2010 — never a later date, older patents are also relevant
- Keep each query under 200 characters
- Use synonyms so patents with different terminology are found
- NEVER use AND operator — Google Patents ignores it, use quoted phrases only
- EVERY query MUST follow this exact structure: ("phrase1" OR "synonym1" OR "synonym2") (CPC1 OR CPC2) after:2010
- The OR between phrases is MANDATORY — without OR Google Patents returns 0 results
- ALL phrases MUST be in double quotes: "keyword phrase" not keyword phrase
- CORRECT:   ("optical connector" OR "fiber optic connector" OR "photonic connector") (H01R OR H04B) after:2010
- CORRECT:   ("wireless transceiver" OR "RF module" OR "radio interface") (H04W OR H04B) after:2010
- INCORRECT: "wireless connector" "RF connector" (H04W) after:2010  ← "wireless connector" not a real patent term
- INCORRECT: ("concept") ("feature") (H01R) after:2010  ← missing OR between phrases"""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=8192,
        messages=[{"role": "user", "content": prompt + "\n\nIMPORTANT: Return compact JSON (no pretty-printing, no newlines inside values)."}]
    )

    text = msg.content[0].text.strip()

    # Log što je AI vratio za debugging
    print(f"[AI] Raw response (first 300 chars): {text[:300]}")

    # Izvuci JSON iz markdown bloka ako postoji
    if "```" in text:
        for part in text.split("```"):
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                text = part
                break

    # Pronađi JSON objekt ako ima teksta prije/poslije
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            text = text[start:end]

    # Očisti problematične znakove unutar JSON stringa
    text = text.replace("\n", " ").replace("\r", " ").replace("\t", " ")

    def _parse_keywords(text):
        data = json.loads(text)
        data["keywords"] = data.get("keywords", [])[:6]
        data.setdefault("keyword_variants", {})
        data.setdefault("search_queries", [])
        data.setdefault("cpc_classes", [])
        return data

    def _fix_query_format(query_str: str) -> str:
        """Automatski popravlja query format ako AI nije stavio OR između fraza."""
        import re
        phrases = re.findall(r'"[^"]+"', query_str)
        if len(phrases) <= 1:
            return query_str  # Ništa za popraviti
        # Provjeri je li prva fraza već unutar zagrade s OR
        first_phrase = phrases[0]
        idx = query_str.find(first_phrase)
        before_first = query_str[:idx].strip()
        if before_first.endswith('('):
            return query_str  # Već ispravno formatirano
        # Nađi dio nakon svih quoted fraza (CPC + after:)
        last_quote_end = query_str.rfind('"') + 1
        after_phrases = query_str[last_quote_end:].strip()
        # Grupiraj fraze s OR
        fixed = f'({" OR ".join(phrases)}) {after_phrases}'.strip()
        print(f"  [FIX] Query popravljen: {fixed[:120]}")
        return fixed

    try:
        data = _parse_keywords(text)
        print(f"[AI] Keywords: {data['keywords']}")
        print(f"[AI] CPC: {data['cpc_classes']}")
        # Auto-fix query format
        for q in data["search_queries"]:
            q["query"] = _fix_query_format(q.get("query", ""))
        print(f"[AI] Queries generated: {len(data['search_queries'])}")
        for q in data["search_queries"]:
            print(f"  [{q.get('label','')}] {q.get('query','')[:120]}")
        return data
    except json.JSONDecodeError as e:
        print(f"[AI] JSON parse error (attempt 1): {e} — pokušavam retry...")
        # Retry — drugi poziv
        try:
            msg2 = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=8192,
                messages=[{"role": "user", "content": prompt + "\n\nCRITICAL: Return ONLY a single-line compact JSON object. No newlines, no markdown, no explanation. Start with { and end with }."}]
            )
            text2 = msg2.content[0].text.strip()
            if "```" in text2:
                for part in text2.split("```"):
                    part = part.strip()
                    if part.startswith("json"):
                        part = part[4:].strip()
                    if part.startswith("{"):
                        text2 = part
                        break
            if not text2.startswith("{"):
                start = text2.find("{")
                end = text2.rfind("}") + 1
                if start != -1 and end > start:
                    text2 = text2[start:end]
            text2 = text2.replace("\n", " ").replace("\r", " ").replace("\t", " ")
            data = _parse_keywords(text2)
            print(f"[AI] Retry uspješan. Keywords: {data['keywords']}")
            return data
        except Exception as e2:
            print(f"[AI] Retry neuspješan: {e2}")
            # Zadnji fallback — samo keywords iz opisa, bez dim_ querija
            words = [w.strip('.,;:()') for w in description.split() if len(w) > 5][:5]
            return {
                "keywords": words,
                "keyword_variants": {},
                "search_queries": [
                    {"label": f"q{i+1}", "query": f'"{w}" (H01R OR H04L OR H04W OR G06F) after:2010'}
                    for i, w in enumerate(words)
                ],
                "cpc_classes": ["H01R", "H04L", "H04W", "G06F"],
                "search_summary": description[:200],
                "core_features": words,
            }


def _analyze_batch(
    client: Any,
    description: str,
    patents: List[Dict[str, Any]],
    batch: List[Dict[str, Any]],
    batch_num: int,
) -> List[Dict[str, Any]]:
    """Analizira jedan batch patenata i vraća filtrirane rezultate."""

    prompt = f"""You are a strict patent similarity expert. Your task is to find patents that are GENUINELY similar to the invention — not just share one common word or concept.

USER INVENTION:
{description}

STEP 1 — Extract exactly 5 core technical features from the invention description above.
These must be the most specific, distinctive features — not generic ones like "connector" or "data transmission".

STEP 2 — For each patent, count ONLY features that are clearly and explicitly present.
similarity = (matched_features / 5) * 100

STRICT SCORING RULES:
- A feature matches ONLY if it is clearly present in the patent, not just loosely related
- Different technical mediums do NOT match each other (e.g. electrical ≠ optical, wireless ≠ wired)
- Same terminology in different contexts does NOT match (e.g. "shielding" in one technology ≠ "shielding" in another)
- Consumer/general purpose applications do NOT match industrial/specialized applications
- System/architecture patents are NOT the same as component/device patents
- A patent that merely mentions a term in passing does NOT match a patent where it is a core feature
- Active electronic devices (modules, transceivers, controllers) are NOT the same as passive components (connectors, cables, sensors)
- "high-speed" or "fast" alone is NOT enough — the specific performance requirement must match
- Do NOT reward patents just for being in the same general field
- similarity_percent must reflect the actual formula: matched_count / total_features × 100
- ONLY include patents with matched_count >= 3 (60%+ similarity)
- Be STRICT — it is better to miss a borderline patent than to include an irrelevant one

PATENTS TO ANALYZE (batch {batch_num}):
{json.dumps(batch, ensure_ascii=False, indent=2)}

Return ONLY a JSON list of patents with matched_count >= 3:
[
  {{
    "index": 0,
    "similarity_percent": 60,
    "total_features": 5,
    "matched_count": 3,
    "matched_features": ["feature1", "feature2", "feature3"],
    "missing_features": ["feature4", "feature5"],
    "explanation": "One sentence explaining the similarity.",
    "overlapping_features": ["overlap1", "overlap2"],
    "differences": ["difference1", "difference2"]
  }}
]

If fewer than 3 features match, do NOT include the patent. Return: [] if none qualify."""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4000,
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
    except json.JSONDecodeError as e:
        print(f"[AI] Batch {batch_num} JSON error: {e}")
        return []

    enriched = []
    for r in results:
        total = r.get("total_features", 1)
        matched = r.get("matched_count", 0)
        sim = r.get("similarity_percent", 0)
        if matched < 3:
            continue
        if sim < 60:
            continue
        idx = r.get("index", -1)
        r["original"] = patents[idx] if isinstance(idx, int) and 0 <= idx < len(patents) else {}
        enriched.append(r)

    print(f"[AI] Batch {batch_num}: {len(results)} analizirano → {len(enriched)} prošlo filter")
    return enriched


def analyze_similarity(description: str, patents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    AI analiza sličnosti — svi batchevi se izvršavaju PARALELNO.
    9 batcheva × 20s serijalno = 180s → paralelno = ~20s.
    """
    if not patents:
        return []

    client = _get_client()

    all_patents_for_ai = []
    for i, p in enumerate(patents):
        assignees = p.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization", "N/A") if assignees else "N/A"
        all_patents_for_ai.append({
            "index": i,
            "source": p.get("source", "USPTO"),
            "title": (p.get("patent_title", "") or "")[:250],
            "abstract": (p.get("patent_abstract", "") or "")[:200],
            "date": p.get("patent_date", ""),
            "assignee": assignee,
        })

    BATCH_SIZE = 20  # 20 patenata — manji batch, manji output, nema JSON truncation
    batches = [
        all_patents_for_ai[i:i + BATCH_SIZE]
        for i in range(0, len(all_patents_for_ai), BATCH_SIZE)
    ]

    print(f"[AI] Analiza {len(patents)} patenata u {len(batches)} batcha ({BATCH_SIZE}/batch) — paralelno")

    all_enriched: List[Dict[str, Any]] = []

    semaphore = threading.Semaphore(2)  # 2 × 3000 = 6000 output tokena/min — ispod limita 10k

    def run_batch_with_limit(client, description, patents, batch, batch_num):
        for attempt in range(3):
            with semaphore:
                try:
                    return _analyze_batch(client, description, patents, batch, batch_num)
                except Exception as e:
                    if "429" in str(e) and attempt < 2:
                        wait = (attempt + 1) * 15
                        print(f"[AI] Batch {batch_num} rate limit, čekam {wait}s...")
                        time.sleep(wait)
                    else:
                        raise
        return []

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {
            executor.submit(run_batch_with_limit, client, description, patents, batch, batch_num): batch_num
            for batch_num, batch in enumerate(batches, start=1)
        }
        for future in as_completed(futures):
            batch_num = futures[future]
            try:
                enriched = future.result()
                all_enriched.extend(enriched)
            except Exception as e:
                print(f"[AI] Batch {batch_num} greška: {e}")

    all_enriched.sort(key=lambda x: x.get("similarity_percent", 0), reverse=True)
    print(f"[AI] Ukupno pronađeno sličnih: {len(all_enriched)}")
    return all_enriched