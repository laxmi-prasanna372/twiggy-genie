# Backend production settings

Start from `.env.example`, set `APP_ENV=production`, and provide the real
PostgreSQL `DATABASE_URL`, a unique high-entropy `JWT_SECRET_KEY`, and the
deployed frontend origin in `CORS_ORIGINS` (comma-separated when needed).
Keep secrets in the hosting provider's secret store. Do not commit `.env`.

Production hides the interactive OpenAPI docs and does not create tables at
application import. Provision the schema before starting the service. This
repository currently has no Alembic migration history; `Base.metadata.create_all`
can create missing tables but does not upgrade existing schemas. Use a reviewed
database migration process for future schema changes before production rollout.

Run the service from this directory with:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Configure the host's health check to `GET /health`. Configure TLS at the
hosting provider or reverse proxy. The browser API origin must be HTTPS and
must match the backend's CORS allowlist.
