# Twiggy Genie

Twiggy Genie is a food ordering application with a FastAPI commerce API, an authenticated MCP server, a Gemini-backed assistant, the existing React/Vite website, and a Streamlit Community Cloud client.

## Current status

This checkout is prepared for deployment but is **not deployed or verified as production-ready**. No live URLs are known yet. The deployed database, email provider, Gemini key, service URLs, and Streamlit secrets must be configured by the project owner. Eight MCP tool registrations are present in source; live MCP Inspector verification remains outstanding. See [ARCHITECTURE.md](ARCHITECTURE.md) and [REQUIREMENTS_CHECKLIST.md](REQUIREMENTS_CHECKLIST.md). Do not treat a source file as proof of a successful external connection.

## Architecture

- `backend/`: FastAPI REST API, SQLAlchemy models, data, agent and MCP tools.
- `frontend/`: existing React + Vite client.
- `streamlit_app.py`: Streamlit-hostable client using existing REST endpoints.
- `render.yaml`: Render blueprint for PostgreSQL, API and standalone MCP services.
- `migrations/`: Alembic bootstrap for the current model metadata.
- `evals/`, `docs/`: existing evaluation and project materials.

## Local setup

Use Python 3.11+, Node.js/npm and PostgreSQL. Copy `.env.example` to `backend/.env`, set a strong local JWT secret and a valid database URL, then run:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The development API creates missing tables from SQLAlchemy metadata. Seed the original dataset with the project import script after reviewing `backend/data/README.md` and the existing seed command. Health is `GET http://127.0.0.1:8000/health`.

Run React separately:

```powershell
cd frontend
npm install
npm run dev
```

The React development proxy and existing API integration remain in place.

## Feature status and test account

| Feature | Local source status | Verified status |
|---|---|---|
| Restaurant search and menus | Existing API and clients | Existing backend tests pass; live DB/browser not verified |
| Login and registration | REST API + Streamlit client | Backend suite pass; SMTP-dependent OTP needs configuration |
| Cart and order approval | REST routes reused in both clients | Backend tests pass; deployment integration not verified |
| Order tracking/cancellation/history | Authenticated order routes; history endpoint added | Backend suite pass; live database not verified |
| AI chat | Gemini backend endpoint | Not live-tested; key/service required |
| MCP | Eight registered source tools, standalone entrypoint | Not Inspector-tested or deployed |
| Deployment | Render blueprint and Streamlit entrypoint | Not deployed |

No demo login credentials are supplied because none were verified or created. Register using an address that can receive the configured email OTP, or use the existing evaluation-token endpoint only for test automation. Do not publish real customer accounts as demo credentials.

## Actual preparation test log

Executed locally in the project workspace:

- `backend/.venv/Scripts/python.exe -m pytest -q` — **37 passed, 3 skipped** (latest backend run after MCP and order-history changes). Skips include tests whose external token/service prerequisites were absent; this is not a production integration pass.
- Official MCP SDK registry enumeration — returned the eight names listed above (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `track_order`, `place_order`, `cancel_order`). This verifies local registration only, not remote authentication or tool execution.
- `npm run lint` — passed (frontend).
- `npm run build` — passed (Vite production bundle, 2,257 modules).
- Render blueprint YAML parse — passed.
- Python syntax check — passed for the changed backend, MCP, Streamlit and migration Python files after fixing a malformed Streamlit try/except block.
- Render deployment, live PostgreSQL, MCP Inspector, Gemini, SMTP and incognito browser — **not run**.

## AI usage log

The backend uses the Google Gemini API through `backend/app/ai_agent.py`; it calls authenticated MCP tools for discovery/menu/cart/preview flows. The Gemini key is configured only as a server environment variable. No real Gemini API call was made during this deployment-preparation work, to avoid using credentials or incurring possible charges. Streamlit chat routes through the same backend endpoint. Model responses are not authoritative for prices or order safety; commerce routes revalidate before placement.

## Streamlit Community Cloud

Set the app entrypoint to `streamlit_app.py`, select Python 3.11 if available, and use the root `requirements.txt`. In Streamlit app settings add:

```toml
API_BASE_URL = "https://YOUR-API-SERVICE.onrender.com"
```

The Streamlit app sends authentication tokens only to the configured API over HTTPS. Email OTP behavior remains whatever the backend email configuration provides. The existing React frontend is retained.

## Render services

Deploy the root `render.yaml` as a Blueprint. The Blueprint uses Free plans at the owner's request. Render Free PostgreSQL expires after 30 days and has no backups; free web services sleep after 15 minutes of inactivity, so this is a demo deployment, not durable production hosting. Set `CORS_ORIGINS` to the exact React origin if hosted, and keep the provided Streamlit origin regex only if the app uses Streamlit Community Cloud. Configure matching `MCP_ISSUER_URL` and `MCP_RESOURCE_SERVER_URL` values on API and MCP services, `MCP_SERVER_URL` on the API (for example `https://YOUR-MCP-SERVICE.onrender.com/mcp`), and `COMMERCE_API_URL` on MCP. Add `GEMINI_API_KEY` and SMTP credentials in Render's secret environment UI. Never put secrets in Git.

Render commands from the blueprint:

- Build: `pip install -r requirements.txt` (service root `backend`).
- API build (also migrates and idempotently imports the actual dataset): `pip install -r requirements.txt && python -m alembic -c alembic.ini upgrade head && python -m app.import_data`.
- API start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- MCP start: `uvicorn app.mcp_entry:app --host 0.0.0.0 --port $PORT`.
- Health: `/health`.

## API and MCP

Interactive API docs are available at `/docs` in development and intentionally disabled in production. Main endpoints include `/api/auth/*`, `/api/search/restaurants`, `/api/restaurants/{id}/menu`, `/api/cart/*`, `/api/orders/*`, and `/api/chat/`. The MCP endpoint uses official Python SDK Streamable HTTP at `/mcp` and verifies Twiggy bearer tokens against the same user database. Its eight tools are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`. Placement and cancellation delegate to the authenticated REST handlers.

## Database and migrations

`DATABASE_URL` must use a PostgreSQL SQLAlchemy URL such as `postgresql+psycopg://...`. The first Alembic revision is a bootstrap baseline built from current model metadata and is suitable for a **fresh database only**. It is not a reviewed migration from a populated legacy schema. Do not run downgrade against data you need. Verify database backup and schema before adopting it on an existing database.

```powershell
$env:DATABASE_URL = "postgresql+psycopg://..."
python -m alembic -c alembic.ini upgrade head
```

Run from project root. Deployment of that baseline is not performed by this repository setup.

## Tests and evaluation

Backend tests are under `backend/`; use `python -m pytest` from `backend` after installing `requirements-dev.txt` and configuring a test database. Frontend checks are `npm run lint` and `npm run build` from `frontend`. Evaluation inputs and scripts are under `evals/`. This README deliberately contains no fabricated production test results. Run the commands in the actual target environment and record their output before submission.

## Security and AI disclosure

The assistant calls Google's Gemini API through the backend and uses MCP tools for commerce discovery and cart actions. A real Gemini request can incur provider charges; no real request was made during preparation. API keys must remain backend-side. Streamlit authentication uses the existing login endpoint and stores the bearer token in the current Streamlit session.

## Known limitations and remaining actions

- No live deployment, production database connectivity check, incognito test or public application URL has been verified.
- Email OTP needs real SMTP settings.
- Gemini needs a valid owner-provided key and an actual test call.
- Existing MCP tool count and individual tool execution need final MCP Inspector verification.
- Fresh database migration baseline needs review before use on any populated database.
- Local Windows PostgreSQL was unavailable on port 5432 during the earlier audit.
- GitHub is already public per the prior read-only audit, but local changes have not been pushed.

## Submission

Do not publish changes or deploy services until the owner authorizes those actions. Before submitting, confirm the competition brief unlock date, run tests against configured services, verify public URLs, inspect Git diff and history for secrets, and record actual results.
