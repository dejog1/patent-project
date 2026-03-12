import os, httpx, json

import os, httpx, json
from dotenv import load_dotenv  # <--- NOVO

load_dotenv()  # <--- NOVO



key = os.getenv("USPTO_API_KEY")
print("KEY:", key)

url = "https://search.patentsview.org/api/v1/patent/"

body = {
    "q": {"_gte": {"patent_year": 2020}},
    "f": ["patent_id", "patent_title"],
    "o": {"per_page": 1, "page": 1},
}

headers = {
    "X-Api-Key": key,
    "Content-Type": "application/json",
    "Accept": "application/json",
}

resp = httpx.post(url, json=body, headers=headers, timeout=30.0)
print("STATUS:", resp.status_code)
print("HEADERS:", resp.headers)
print("BODY:", resp.text[:500])
