# Round 2 readiness checklist

Status reflects local inspection and execution only. A file's existence is not a runtime pass.

| Area | Evidence / location | Status |
|---|---|---|
| Existing React application retained | `frontend/` | PASS (preserved) |
| FastAPI entrypoint and health route | `backend/app/main.py`, `/health` | PASS (source verified) |
| Production CORS requires explicit origins | `backend/app/main.py` | PASS (source changed; runtime test pending) |
| Render API/Postgres/MCP blueprint | `render.yaml` | NOT VERIFIED (not deployed) |
| Standalone MCP Streamable HTTP entrypoint | `backend/app/mcp_entry.py` | NOT VERIFIED (client connection pending) |
| MCP registered tool inventory (eight required names) | `backend/app/mcp_server.py` | NOT VERIFIED (eight source registrations; Inspector not run) |
| Database bootstrap migration | `alembic.ini`, `migrations/` | NOT VERIFIED (DB unavailable; fresh database only) |
| Streamlit compatibility interface | `streamlit_app.py`, root `requirements.txt` | NOT VERIFIED (dependencies/app not launched) |
| Existing REST-backed cart/order/chat flows | API routes and `streamlit_app.py` | NOT VERIFIED (integration needs running services) |
| Gemini integration | `backend/app/ai_agent.py` | NOT VERIFIED (no live request; credential/cost gated) |
| SMTP registration verification | `backend/app/auth_routes.py` | NOT VERIFIED (provider credentials required) |
| Secret files ignored | `.gitignore`, backend env example | PASS (working-tree scan previously had no common secret patterns; scan is not exhaustive) |
| GitHub visibility | Prior read-only GitHub audit | PASS (repository reported public; local changes not pushed) |
| Backend tests / live database | Backend tests; PostgreSQL unavailable on local port 5432 | NOT VERIFIED |
| Frontend lint/build | Prior actual frontend checks | PASS (last known lint/build passed before these deployment edits) |
| Public deploy and incognito test | No deployed URLs | NOT VERIFIED |
| Complete competition submission readiness | Multiple deployment/integration gates remain | FAIL |
