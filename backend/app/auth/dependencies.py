import hashlib
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.entities import APIKey, Role, TenantUser, UserSession


async def get_current_user(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> TenantUser:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    try:
        payload = decode_access_token(authorization.split(" ", 1)[1])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    session = await db.scalar(select(UserSession).where(UserSession.id == payload["sid"]))
    if not session or session.is_revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked")

    redis = request.app.state.redis
    if await redis.sismember("revoked_sessions", session.id):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked")

    user = await db.scalar(select(TenantUser).where(TenantUser.id == payload["sub"]))
    if not user or not user.is_active or user.is_suspended:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User disabled")
    request.state.auth_context = {"actor_type": "user", "actor_id": user.id, "tenant_id": user.tenant_id}
    return user


async def get_current_tenant_id(user: Annotated[TenantUser, Depends(get_current_user)]) -> str:
    return user.tenant_id


def require_role(*roles: Role):
    async def _require(user: Annotated[TenantUser, Depends(get_current_user)]) -> TenantUser:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user

    return _require


async def get_api_key_context(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    x_api_key: Annotated[str | None, Header()] = None,
) -> APIKey:
    if not x_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API key")
    hashed = hashlib.sha256(x_api_key.encode("utf-8")).hexdigest()
    api_key = await db.scalar(select(APIKey).where(APIKey.hashed_key == hashed))
    if not api_key or api_key.is_revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    request.state.auth_context = {"actor_type": "api_key", "actor_id": api_key.id, "tenant_id": api_key.tenant_id}
    return api_key


async def get_ingest_context(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header()] = None,
) -> dict:
    if x_api_key:
        api_key = await get_api_key_context(request, db, x_api_key)
        return {"actor_type": "api_key", "actor_id": api_key.id, "tenant_id": api_key.tenant_id}
    if authorization and authorization.startswith("Bearer "):
        user = await get_current_user(request, db, authorization)
        return {"actor_type": "user", "actor_id": user.id, "tenant_id": user.tenant_id}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing ingest credentials")
