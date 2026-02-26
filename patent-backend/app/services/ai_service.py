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


def extract_search_keywords(description: str) -> Dict[str, Any]:
    """
    Generate short, patent-realistic keywords and concept groups for USPTO search.

    KEY INSIGHT: Patent titles and abstracts use short, specific technical terms.
    Long phrases like "wireless connector high-speed data transfer" NEVER appear
    verbatim in any patent. Short phrases like "wireless connector", "IoT gateway",
    "AES encryption" DO appear and can be combined with AND for precision.
    """
    client = _get_client()

    prompt = f"""You are a USPTO patent search expert with deep knowledge of how patents are actually written.

INVENTION IDEA:
{description}

Your task: generate search terms that will ACTUALLY MATCH text in USPTO patent titles and abstracts.

CRITICAL RULES:
1. SHORT keywords only — max 3 words each. Long phrases like "wireless connector high-speed data transfer" NEVER appear verbatim in patents. "wireless connector" and "IoT gateway" DO.
2. Use real patent vocabulary — terms that patent attorneys actually write, not marketing language.
3. concept_groups are sets of short terms that should ALL appear together in a relevant patent (combined with AND). Each group targets one aspect of the invention.

Return ONLY valid JSON (no markdown, no comments):
{{
  "keywords": [
    "short term 1",
    "short term 2",
    "short term 3",
    "short term 4",
    "short term 5",
    "short term 6"
  ],
  "concept_groups": [
    ["term1", "term2", "term3"],
    ["termA", "termB", "termC"],
    ["termX", "termY"]
  ],
  "cpc_classes": ["most specific CPC code", "second CPC", "third CPC", "fourth CPC", "fifth CPC"],
  "search_summary": "1-2 sentences describing the core patentable invention"
}}

KEYWORD EXAMPLES (good vs bad):
BAD: "wireless connector high-speed data transfer" (too long, never in patents)
GOOD: "wireless connector", "high-speed data", "data transfer"

BAD: "built-in AES encryption wireless transceiver" (never in patents)
GOOD: "AES encryption", "wireless transceiver", "encrypted communication"

BAD: "IoT sensor cloud platform communication" (too long)
GOOD: "IoT sensor", "cloud platform", "sensor network"

CONCEPT GROUP EXAMPLES:
For "wireless encrypted IoT connector":
  ["wireless", "connector", "encryption"]  <- AND query: finds patents with all 3 words
  ["IoT", "sensor", "gateway"]             <- AND query: finds IoT gateway patents
  ["AES", "wireless", "communication"]     <- AND query: finds encrypted wireless patents"""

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
        # Enforce: keywords must be max 3 words
        data["keywords"] = [kw for kw in data.get("keywords", []) if len(kw.split()) <= 3]
        return data
    except json.JSONDecodeError:
        words = description.split()
        return {
            "keywords": words[:6],
            "concept_groups": [words[:3], words[3:6]],
            "cpc_classes": ["H04L", "G06F13"],
            "search_summary": description[:200],
        }


def analyze_similarity(description: str, patents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Analyze top 40 most relevant patents.
    Return ONLY those with >= 70% similarity, sorted highest first.
    """
    if not patents:
        return []

    client = _get_client()

    patents_for_ai = []
    for i, p in enumerate(patents[:40]):
        assignees = p.get("assignees", []) or []
        assignee = assignees[0].get("assignee_organization", "N/A") if assignees else "N/A"
        patents_for_ai.append({
            "index": i,
            "title": (p.get("patent_title", "") or "")[:150],
            "abstract": (p.get("patent_abstract", "") or "")[:500],
            "date": p.get("patent_date", ""),
            "assignee": assignee
        })

    prompt = f"""You are a patent similarity expert. Analyze the similarity between the user's invention and each patent below.

USER INVENTION:
{description}

PATENTS TO ANALYZE:
{json.dumps(patents_for_ai, ensure_ascii=False, indent=2)}

For each patent, determine if it covers the same or very similar invention as the user's idea.

Return ONLY a JSON list (no comments). Use the exact "index" from the list above:
[
  {{
    "index": 0,
    "similarity_percent": 92,
    "explanation": "Detailed explanation of why this patent is similar (2-3 sentences)",
    "overlapping_features": ["specific overlapping technical feature 1", "feature 2", "feature 3"],
    "differences": ["key difference 1", "difference 2"]
  }}
]

RULES:
- Include ONLY patents with >= 70% similarity. Skip everything below 70%.
- Sort from highest to lowest similarity_percent.
- If no patents reach 70%, return an empty list: []"""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=8096,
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

    enriched = []
    for r in results:
        if r.get("similarity_percent", 0) < 70:
            continue
        idx = r.get("index", -1)
        r["original"] = patents[idx] if isinstance(idx, int) and 0 <= idx < len(patents) else {}
        enriched.append(r)

    enriched.sort(key=lambda x: x.get("similarity_percent", 0), reverse=True)
    return enriched