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
    client = _get_client()

    prompt = f"""You are a USPTO patent search expert with deep knowledge of how patents are actually written.

INVENTION IDEA:
{description}

Your task: generate search terms that will ACTUALLY MATCH text in USPTO patent titles and abstracts.

CRITICAL RULES:
1. SHORT keywords only — max 3 words each.
2. Use real patent vocabulary — terms that patent attorneys actually write.
3. concept_groups are sets of short terms that should ALL appear together in a relevant patent (AND logic).
4. Extract ALL key technical concepts from the description — do not focus on just one word.
5. core_features must list every distinct technical aspect of the invention (aim for 5-7 features).

Return ONLY valid JSON (no markdown, no comments):
{{
  "keywords": ["term1", "term2", "term3", "term4", "term5", "term6"],
  "concept_groups": [
    ["term1", "term2", "term3"],
    ["termA", "termB", "termC"],
    ["termX", "termY"]
  ],
  "cpc_classes": ["CPC1", "CPC2", "CPC3", "CPC4", "CPC5"],
  "search_summary": "1-2 sentences describing the core patentable invention",
  "core_features": ["feature1", "feature2", "feature3", "feature4", "feature5", "feature6", "feature7"]
}}

For concept_groups, each group should combine DIFFERENT aspects of the invention so searches cover all dimensions."""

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
            "cpc_classes": ["H04L", "G06F13"],
            "search_summary": description[:200],
            "core_features": words[:6],
        }


def analyze_similarity(description: str, patents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Analyze patents for similarity.
    Threshold: patent must match at least 60% of core features.
    This is more lenient than 70% to avoid missing genuine matches.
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

    prompt = f"""You are a strict patent similarity expert.

USER INVENTION:
{description}

STEP 1 — Extract core features:
List every distinct technical aspect of this invention. Aim for 5-7 features.

STEP 2 — Score each patent:
For each patent, check how many of the core features it covers.
Use this formula: similarity = (matched_features / total_features) * 100

SCORING RULES:
- Count only features CLEARLY present in the patent title/abstract
- A feature is NOT matched just because one word overlaps — the concept must be genuinely present
- Minimum threshold: patent must match at least 4 out of the core features
- If total_features < 4, patent must match all of them

PATENTS TO ANALYZE:
{json.dumps(patents_for_ai, ensure_ascii=False, indent=2)}

Return ONLY a JSON list. Include ONLY patents that meet the 60% feature threshold:
[
  {{
    "index": 0,
    "similarity_percent": 75,
    "total_features": 6,
    "matched_count": 4,
    "matched_features": ["feature1", "feature2", "feature3", "feature4"],
    "missing_features": ["feature5", "feature6"],
    "explanation": "2-3 sentences explaining why this is genuinely similar",
    "overlapping_features": ["specific technical overlap 1", "overlap 2"],
    "differences": ["specific difference 1", "difference 2"]
  }}
]

If no patents meet the 60% threshold, return: []"""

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
        total = r.get("total_features", 1)
        matched = r.get("matched_count", 0)
        # Python-side verification: require at least 4 matched features
        min_required = min(4, total)
        if matched < min_required:
            print(f"[FILTER] Rejected idx={r.get('index')} — {matched}/{total} features ({min_required} required)")
            continue
        if r.get("similarity_percent", 0) < 60:
            continue
        idx = r.get("index", -1)
        r["original"] = patents[idx] if isinstance(idx, int) and 0 <= idx < len(patents) else {}
        enriched.append(r)

    enriched.sort(key=lambda x: x.get("similarity_percent", 0), reverse=True)
    return enriched