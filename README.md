# MCP Agent Control Plane

MCP Agent Control Plane is a production-oriented observability, governance, and control-plane platform for external agents. It does not replace LangChain, LangGraph, MCP-based, or custom agent runtimes. Instead, it sits beside them and centralizes runtime traces, spans, tool calls, model calls, approvals, policies, audit trails, budgets, quotas, evaluation results, and bad-case management.

## Why this project exists

Production agent systems need a governance plane that is separate from business execution:

- external agents keep running in their existing runtimes
- this platform ingests run metadata and trace telemetry
- MCP tools become a governed integration layer with registry, policy, approval, and audit
- tenants, apps, API keys, sessions, quotas, and budgets get first-class control-plane treatment

This is intentionally different from a business-facing multi-agent app or an agent workflow orchestrator. The repository focuses on the observability, control, and governance layer around real agents already running elsewhere.

## MCP's role in the system

MCP is a concrete system boundary here, not a README-only concept:

- MCP tool registry stores tool metadata, category, risk level, access mode, disabled/deprecated state, and server identity
- MCP tool policies express tenant/app scoped allow, deny, or approval-required rules
- MCP tool call ingestion records tenant, app, run, trace, span, actor, approval state, policy decision, latency, and errors
- approvals and audit events let operators review and explain why a risky tool call was blocked, routed to manual approval, or allowed
- external MCP wrappers can push callback-style telemetry into `/ingest/tool-calls` or `/ingest/batch`

## Core architecture

- `backend/`: FastAPI, Pydantic v2, SQLAlchemy Async, Alembic, PostgreSQL-only persistence, Redis-backed rate limiting and worker queue
- `frontend/`: React + Vite + TypeScript control console, shipped as static assets behind Nginx in container deployments
- `monitoring/`: Prometheus, Grafana provisioning, Alertmanager config, alert rules
- `ops/`: preflight, smoke tests, tenant bootstrap, release approval, backup/restore scripts, runbooks
- `.github/workflows/ci.yml`: PostgreSQL + Redis CI, Alembic migrate, backend tests, frontend build

## Core capabilities implemented

- auth, login state, JWT sessions, tenant RBAC, session revoke, API key revoke
- multi-tenant tenant/app/user/API key/quota model
- MCP tool registry and policy governance
- release gate validation for sensitive config mutations
- run/trace/span/tool-call/model-call ingestion APIs
- run detail query APIs for trace, spans, tool calls, and model calls
- approval workflow for risky tool calls
- audit trail for auth, config, app, key, approval, and ingest events
- budget and token accounting
- eval run queueing, result persistence, bad case tracking
- Prometheus `/metrics`, Grafana dashboard, Alertmanager placeholder route
- Docker Compose stack for frontend, backend, worker, migrate, PostgreSQL, Redis, Prometheus, Grafana, Alertmanager

## Frontend modules

- Login
- Dashboard / Ops Status
- Runtime Apps / Agent Apps
- MCP Tools / Tool Policies
- Model Endpoints / Model Policies / Routing Rules
- Runs
- Run Detail with trace/span/tool/model views
- Approvals
- Bad Cases / Eval Results
- Tenants / Users / API Keys
- Audit Events

## Local startup

### Docker Compose

```bash
docker compose up --build
```

Main endpoints after startup:

- frontend: [http://localhost:15173](http://localhost:15173)
- backend API: [http://localhost:18000](http://localhost:18000)
- Prometheus: [http://localhost:19090](http://localhost:19090)
- Grafana: [http://localhost:13000](http://localhost:13000)
- Alertmanager: [http://localhost:19093](http://localhost:19093)

Compose isolation defaults:

- project name: `mcp-agent-control-plane`
- network: `mcp-agent-control-plane-net`
- host ports are shifted away from the common defaults to reduce collisions with existing local stacks
- frontend traffic goes through Nginx and proxies API calls to `/api/*`, which mirrors the production path layout
- default local mode is `staging` with release-gate enforcement enabled so the stack behaves closer to a real rollout
- copy `.env.compose.example` to `.env` if you want to override ports or image sources without editing `docker-compose.yml`

Default bootstrap admin:

- email: `admin@example.com`
- password: `ChangeMe123!`

For a safer local bring-up, override `DEFAULT_ADMIN_EMAIL` and `DEFAULT_ADMIN_PASSWORD` in your `.env` before first boot.

### Backend without Docker

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -e .[dev]
alembic upgrade head
uvicorn app.main:app --reload
```

The backend requires PostgreSQL and Redis. There is no SQLite fallback in code or compose.

### Frontend without Docker

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL=http://localhost:18000` when running the frontend dev server against the Dockerized backend, or rely on the baked-in `/api` path when serving the built container image.

## Monitoring and observability

- Prometheus scrapes `/metrics`
- Grafana auto-loads the MCP Control Plane dashboard
- Alertmanager ships with a placeholder webhook receiver that must be replaced in real environments
- `/ops/status` summarizes DB, Redis, approval backlog, and failed tool calls

## Demo ingestion flow

1. Log in as admin and create a tenant, tenant user, API key, and agent app.
2. Use the tenant API key to call `/ingest/runs`, `/ingest/traces`, `/ingest/spans`, `/ingest/tool-calls`, and `/ingest/model-calls`.
3. Open the Runs page and inspect the run detail timeline.
4. Register a high-risk MCP tool and create a `require_approval` policy.
5. Ingest a matching tool call and review the pending approval in the Approvals page.

## What still depends on real infrastructure

The repository is built to the point where the remaining gap is real deployment plumbing:

- managed PostgreSQL and Redis
- container registry and image promotion
- production secrets, TLS, ingress, and DNS
- real Alertmanager receivers
- real external agent and MCP wrapper integrations

See [DEPLOYMENT.md](./DEPLOYMENT.md) for production rollout details.
