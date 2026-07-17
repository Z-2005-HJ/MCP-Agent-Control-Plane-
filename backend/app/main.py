from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.api.router import api_router
from app.auth.bootstrap import ensure_default_admin
from app.core.config import get_settings
from app.core.middleware import (
    MetricsMiddleware,
    RedisRateLimitMiddleware,
    RequestBodyLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.core.startup import run_startup_checks
from app.db.session import SessionLocal, redis_client
from app.observability.metrics import render_metrics

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = redis_client
    app.state.db_factory = SessionLocal
    await run_startup_checks(app, settings)
    async with SessionLocal() as session:
        await ensure_default_admin(session)
    yield
    await redis_client.close()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestBodyLimitMiddleware)
app.add_middleware(RedisRateLimitMiddleware)
app.add_middleware(MetricsMiddleware)
app.include_router(api_router)
app.add_api_route("/metrics", render_metrics, methods=["GET"], include_in_schema=False)

