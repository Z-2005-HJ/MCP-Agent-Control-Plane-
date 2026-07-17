from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import SessionLocal, redis_client

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> dict:
    async with SessionLocal() as session:
        await session.execute(text("SELECT 1"))
    await redis_client.ping()
    return {"status": "ready"}

