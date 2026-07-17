from fastapi import APIRouter

from app.api.routes import admin, agent_apps, approvals, auth, evals, health, ingest, mcp, models, ops, runs, tenant

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(ops.router, tags=["ops"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(tenant.router, prefix="/tenant", tags=["tenant"])
api_router.include_router(agent_apps.router, prefix="/agent-apps", tags=["agent-apps"])
api_router.include_router(mcp.router, prefix="/mcp", tags=["mcp"])
api_router.include_router(models.router, prefix="/models", tags=["models"])
api_router.include_router(ingest.router, prefix="/ingest", tags=["ingest"])
api_router.include_router(runs.router, prefix="/runs", tags=["runs"])
api_router.include_router(approvals.router, prefix="/approvals", tags=["approvals"])
api_router.include_router(evals.router, tags=["eval"])
