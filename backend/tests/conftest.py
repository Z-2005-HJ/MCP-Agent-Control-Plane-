import os

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/controlplane_test")
os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:6379/0")
os.environ.setdefault("APP_OPERATIONS_MODE", "development")
os.environ.setdefault("TRUSTED_HOSTS", '["testserver","localhost","127.0.0.1"]')

from app.db.base import Base  # noqa: E402
from app.db.session import redis_client  # noqa: E402
from app.main import app  # noqa: E402

TEST_ENGINE = create_async_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
TestSessionLocal = async_sessionmaker(TEST_ENGINE, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True)
async def reset_state():
    async with TestSessionLocal() as session:
        if Base.metadata.sorted_tables:
            tables = ", ".join(table.name for table in reversed(Base.metadata.sorted_tables))
            await session.execute(text(f"TRUNCATE {tables} CASCADE"))
            await session.commit()
    await redis_client.flushdb()
    yield


@pytest_asyncio.fixture
async def client():
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as test_client:
            yield test_client


@pytest_asyncio.fixture
async def db_session():
    async with TestSessionLocal() as session:
        yield session


async def login(client: AsyncClient, email: str = "admin@example.com", password: str = "ChangeMe123!") -> str:
    response = await client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


async def create_tenant(client: AsyncClient, token: str, name: str = "Acme", slug: str = "acme") -> dict:
    response = await client.post(
        "/admin/tenants",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": name, "slug": slug},
    )
    assert response.status_code == 200, response.text
    return response.json()


async def create_tenant_user(client: AsyncClient, token: str, tenant_id: str, email: str = "ops@acme.com") -> dict:
    response = await client.post(
        f"/admin/tenants/{tenant_id}/users",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": email, "full_name": "Acme Ops", "password": "AcmePass123!", "role": "admin"},
    )
    assert response.status_code == 200, response.text
    return response.json()


async def create_api_key(client: AsyncClient, token: str, tenant_id: str) -> str:
    response = await client.post(
        f"/admin/tenants/{tenant_id}/keys",
        headers={"Authorization": f"Bearer {token}"},
        json={"label": "ingest-key", "scopes": ["ingest:runs", "ingest:traces", "ingest:tools"]},
    )
    assert response.status_code == 200, response.text
    return response.json()["raw_key"]
