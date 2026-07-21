# PromptShield API — Backend Foundation

A clean, modular FastAPI backend foundation for the PromptShield LLM
Security Testing Framework. This is intentionally scoped to
infrastructure only — no scanning, payload execution, LLM
integrations, auth, or persistence yet. Those will be added as
separate feature modules on top of this foundation.

## Stack

- Python 3.11+
- FastAPI
- Pydantic v2 / pydantic-settings
- Uvicorn

## Project structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app factory, CORS, router mount
│   ├── core/
│   │   ├── config.py           # Pydantic settings (env-based config)
│   │   ├── logging.py          # Structured logging setup
│   │   └── exceptions.py       # Global exception handlers
│   ├── api/
│   │   └── routes/
│   │       ├── api_v1.py       # Aggregates all v1 routes
│   │       └── health.py       # GET /api/v1/health
│   ├── schemas/
│   │   └── common.py           # Shared Pydantic response models
│   ├── services/
│   │   └── health_service.py   # Service layer example
│   └── utils/
│       └── datetime.py         # Small shared helpers
├── tests/
│   └── test_health.py
├── requirements.txt
├── pytest.ini
├── .env.example
└── README.md
```

## Setup

**1. Create and activate a virtual environment**

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure environment variables**
```bash
cp .env.example .env
```
Adjust `.env` as needed. `BACKEND_CORS_ORIGINS` defaults to the Vite
dev server (`http://localhost:5173`).

## Run the API

```bash
uvicorn app.main:app --reload
```

- API root: http://127.0.0.1:8000/
- Health check: http://127.0.0.1:8000/api/v1/health
- Interactive docs (Swagger UI): http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json

## Run tests

```bash
pytest
```

## Adding a new feature later

1. Add a schema in `app/schemas/<feature>.py`.
2. Add a service in `app/services/<feature>_service.py` for the logic.
3. Add a router in `app/api/routes/<feature>.py`.
4. Register it in `app/api/routes/api_v1.py` via `include_router`.

No other file needs to change — `main.py` only ever mounts
`api_router`, so new features stay isolated from the app shell.

## Security notes

- No secrets are hardcoded anywhere in source; all config comes from
  environment variables via `app/core/config.py`.
- `.env` is gitignored; only `.env.example` (no real values) is
  committed.
- CORS never uses a wildcard — origins must be explicitly listed in
  `BACKEND_CORS_ORIGINS`.
- All request/response bodies are validated through Pydantic models.
