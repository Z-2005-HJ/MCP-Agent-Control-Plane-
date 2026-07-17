from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import Settings
from app.db.session import redis_client


async def run_startup_checks(app: FastAPI, settings: Settings) -> None:
    async with app.state.db_factory() as session:
        await session.execute(text("SELECT 1"))
    await redis_client.ping()

    if settings.is_production:
        if settings.secret_key.get_secret_value() == "change-me-in-production":
            raise RuntimeError("Production secret key must be overridden.")
        if not settings.release_gate_enforced:
            raise RuntimeError("Production requires release gate enforcement.")
        if "*" in settings.trusted_hosts:
            raise RuntimeError("Production trusted hosts cannot be wildcard.")
        if any(host in {"localhost", "127.0.0.1", "backend"} for host in settings.trusted_hosts):
            raise RuntimeError("Production trusted hosts must only include real ingress hostnames.")
        if "*" in settings.cors_origins:
            raise RuntimeError("Production CORS origins cannot be wildcard.")
        if any("localhost" in origin or "127.0.0.1" in origin for origin in settings.cors_origins):
            raise RuntimeError("Production CORS origins must only include real frontend origins.")
        if settings.default_admin_password.get_secret_value() == "ChangeMe123!":
            raise RuntimeError("Production bootstrap admin password must be overridden.")
        if settings.default_admin_email == "admin@example.com":
            raise RuntimeError("Production bootstrap admin email must be overridden.")
