# 🔍 Patent Search - Data Connectivity

Aplikacija za pretragu USPTO baze patenata za ideje iz područja data connectivity.

## Arhitektura

```
patent-project/
├── patent-backend/          # FastAPI + PostgreSQL + USPTO + Claude AI
│   ├── app/
│   │   ├── main.py          # FastAPI app, CORS, routeri
│   │   ├── api/
│   │   │   ├── search.py    # POST /api/search/ - glavna ruta
│   │   │   └── patents.py   # GET /api/patents/ - CRUD
│   │   ├── db/
│   │   │   └── session.py   # SQLAlchemy engine + SessionLocal
│   │   ├── models/
│   │   │   └── patent.py    # Patent + SearchQuery SQLAlchemy modeli
│   │   ├── schemas/
│   │   │   └── patent.py    # Pydantic sheme (request/response)
│   │   ├── services/
│   │   │   ├── search_service.py  # Orchestrator: USPTO + AI
│   │   │   └── ai_service.py      # Claude AI: keywords + similarity
│   │   └── integrations/
│   │       └── uspto_client.py    # PatentsView API klijent
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
│
├── patent-frontend/         # React + TypeScript + Tailwind
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── SearchForm.tsx     # Unos opisa ideje
│   │   │   └── SearchResults.tsx  # Prikaz sličnih patenata
│   │   └── types/
│   │       └── patent.ts          # TypeScript tipovi
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
│
├── docker-compose.yml
└── .env.example
```

## Tok pretrage

```
Korisnik upiše opis ideje
        ↓
[Korak 1] Claude AI ekstrahira ključne pojmove + CPC klase
        ↓
[Korak 2] USPTO PatentsView API - pretraga baze patenata
          - Full-text pretraga naslova i apstrakta
          - Pretraga po CPC klasifikacijama
        ↓
[Korak 3] Claude AI analizira sličnost (0-100%) za svaki patent
          - Razina: VISOKA (≥70%) / SREDNJA (40-69%) / NISKA (<40%)
          - Objašnjenje sličnosti
          - Preklapajuće karakteristike i razlike
        ↓
Frontend prikazuje rezultate grupirane po razini sličnosti
        ↓
Korisnik ocjenjuje je li pretraga bila dobra → nova pretraga po potrebi
```

---

## Pokretanje (preporučeno: Docker)

### Preduvjeti
- Docker + Docker Compose
- USPTO API key: https://developer.uspto.gov/ *(besplatno)*
- Anthropic API key: https://console.anthropic.com/

### 1. Kloniraj / raspakuj projekt

```bash
cd patent-project
```

### 2. Postavi API ključeve

```bash
cp .env.example .env
# Uredi .env i unesi svoje API ključeve
```

### 3. Pokretanje

```bash
docker-compose up --build
```

### 4. Otvori u browseru

- **Frontend**: http://localhost:3000
- **Backend API docs**: http://localhost:8000/docs

---

## Pokretanje bez Dockera (lokalno)

### Backend

```bash
cd patent-backend

# Instaliraj Python ovisnosti
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/Mac

pip install -r requirements.txt

# Postavi env varijable
cp .env.example .env
# Uredi .env s tvojim API ključevima i DATABASE_URL

# Pokreni PostgreSQL lokalno (ili koristi Docker samo za DB)
docker run -d --name patents-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=patents_db -p 5432:5432 postgres:16

# Pokrni backend
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd patent-frontend

npm install
npm run dev
```

---

## API Endpoints

### `POST /api/search/`
Glavna ruta - pretraga patenata.

**Request:**
```json
{
  "description": "Bežični konektor za IoT uređaje s ugrađenom enkripcijom"
}
```

**Response:**
```json
{
  "description": "...",
  "keywords": ["IoT connector", "wireless data", "encryption", "..."],
  "cpc_classes": ["H04L", "H04W"],
  "search_summary": "Tražimo patente za...",
  "total_found": 28,
  "has_high_similarity": false,
  "message": "Pronađeni su djelomično slični patenti...",
  "similar_patents": [
    {
      "patent_number": "US10892911B2",
      "title": "Secure IoT data connector",
      "similarity_percent": 72,
      "similarity_level": "VISOKA",
      "explanation": "Patent opisuje...",
      "overlapping_features": ["enkripcija", "bežični prijenos"],
      "differences": ["nema IoT fokus"],
      "uspto_link": "https://patents.google.com/patent/US10892911B2"
    }
  ]
}
```

### `GET /api/patents/`
Lista patenata u lokalnoj PostgreSQL bazi (cache).

### `GET /api/patents/{publication_number}`
Jedan patent po broju.

### `GET /health`
Health check.

---

## Napomena

Ova aplikacija je informativna i ne predstavlja pravno mišljenje.
Za preciznu procjenu patentabilnosti konzultiraj ovlaštenog patent odvjetnika.
