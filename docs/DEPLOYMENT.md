# Deployment Guide — ImmoPredict Maroc

## 1. Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` and replace `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, and `CSRF_SECRET_KEY`.
2. In production, set:
   - `ENVIRONMENT=production`
   - `COOKIE_SECURE=true` (behind HTTPS reverse proxy)
   - `PAYMENT_SANDBOX_ENABLED=false`
   - `PAYMENT_PROVIDER=payzone` (or `cmi`) with valid merchant credentials.
3. Run:
   ```bash
   docker compose up -d --build
   ```
   Or on Windows:
   ```bat
   start_project.bat
   ```

## 2. Provisioning an Administrator Account

Run inside the backend container (or local backend virtualenv):

```bash
python -m app.core.bootstrap_admin --email admin@yourdomain.ma --password "StrongAdminPassword!"
```

## 3. Database Migrations

The backend container automatically executes `alembic upgrade head` on startup before launching Uvicorn. To generate new migrations after schema changes:

```bash
cd backend
alembic revision --autogenerate -m "describe_change"
alembic upgrade head
```

## 4. Production Checklist

- Terminate TLS (HTTPS) via Nginx, Caddy, Traefik, or cloud load balancer.
- Restrict `CORS_ORIGINS` to your production frontend domain.
- Mount or back up PostgreSQL volume `postgres_data` regularly.
- Keep `ml_artifacts/immo_artifacts.pkl` read-only and verify `ML_ARTIFACT_SHA256` matches `069a99e037a4190ef58dbb1c650763edb3daec01822e6f7125d43c77957e42d6`.
