# Deployment Guide

## Production configuration

1. Copy `.env.production.example` to `.env.production` or into your secret manager.
2. Replace `SECRET_KEY`, PostgreSQL credentials, Redis credentials, bootstrap admin credentials, `TRUSTED_HOSTS`, and `CORS_ORIGINS`.
3. Keep `APP_OPERATIONS_MODE=production` and `RELEASE_GATE_ENFORCED=true`.
4. Keep `POSTGRES_PORT`, `REDIS_PORT`, `BACKEND_PORT`, `PROMETHEUS_PORT`, `GRAFANA_PORT`, and `ALERTMANAGER_PORT` loopback-only unless you intentionally need direct host access.
5. Replace the Alertmanager placeholder receiver before opening the stack to real traffic.

## Production launch

```bash
docker compose --env-file .env.production up -d --build
```

Public traffic should terminate at the `frontend` service. It serves the built SPA via Nginx and proxies browser API calls to `/api/*`, so the browser only needs one origin.

## Environment variables

- `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB`: database container bootstrap values for the production Compose stack
- `DATABASE_URL`: PostgreSQL DSN using `asyncpg`
- `REDIS_PASSWORD` / `REDIS_URL`: Redis auth settings for the queue and rate-limiter
- `TRUSTED_HOSTS`: JSON array for `TrustedHostMiddleware`
- `CORS_ORIGINS`: JSON array for the frontend origin set
- `APP_ENV` / `APP_OPERATIONS_MODE`: runtime environment and production guardrails
- `REQUEST_BODY_LIMIT_BYTES`: request body cap
- `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS`: Redis-backed rate limit controls
- `FRONTEND_PORT`: published Nginx port for the user-facing entrypoint
- `POSTGRES_PORT` / `REDIS_PORT` / `BACKEND_PORT`: optional direct host bindings, typically loopback-only on a single host
- `PROMETHEUS_PORT` / `GRAFANA_PORT` / `ALERTMANAGER_PORT`: optional published monitoring ports, typically loopback-only on a single host

## Alembic migration

```bash
cd backend
alembic upgrade head
```

The platform is PostgreSQL-only. Do not configure SQLite for development or fallback deployment paths.

## Tenant initialization

1. Start the stack and log in with the bootstrap admin.
2. Run `ops/bootstrap-tenant.ps1 -AdminPassword '<bootstrap-password>'` or call `POST /admin/tenants`.
3. Create tenant users and API keys.
4. Register agent apps, MCP tools, model endpoints, and policies before production traffic.

## Release gate

Sensitive config writes can be locked behind release approval:

1. Submit `POST /admin/config-approvals`.
2. Review and approve the request.
3. Pass `X-Release-Approval-ID` when changing MCP tool policies, model policies, or routing rules in production.

This preserves a clear audit trail for risky governance changes.

## Backup and restore

- PostgreSQL: `ops/backup-postgres.sh` and `ops/restore-postgres.sh`
- Redis: `ops/backup-redis.sh` and `ops/restore-redis.sh`
- Run the post-restore smoke checks from `ops/smoke-test.ps1`

The observability, tracing, and evaluation layer must be restored with the main dataset because tool-call audit history, budget accounting, approvals, and bad-case analysis are all production records, not disposable telemetry.

## Rollback

1. Roll back application images.
2. If a schema-changing release was applied, restore the matching PostgreSQL backup.
3. Restore Redis if queue or revocation state integrity matters.
4. Re-run `alembic upgrade head` only if the rollback target expects the same schema head.
5. Execute `ops/smoke-test.ps1`.

## Smoke test

```powershell
./ops/smoke-test.ps1 -ApiBase http://localhost:18000 -AdminPassword '<bootstrap-password>'
```

## Observability and evaluation layer

Keep the observability layer enabled in production because it powers:

- run timeline reconstruction
- tool-call latency and failure analysis
- token and cost accounting
- approval queue operations
- eval results and bad-case management
- auditability across tenants, apps, and keys

## Alertmanager placeholder replacement

`monitoring/alertmanager/alertmanager.yml` ships with a placeholder webhook. Replace it with your real receivers, for example:

- Slack webhook
- PagerDuty
- Opsgenie
- internal incident gateway

Update routes by severity and tenant criticality before exposing the stack to production traffic.
