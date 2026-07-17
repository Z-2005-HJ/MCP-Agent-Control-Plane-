from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.entities import TenantUser, UserSession
from app.schemas.api import LoginRequest, MeResponse, MessageResponse, TokenResponse
from app.services.audit import write_audit_event

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    user = await db.scalar(select(TenantUser).where(TenantUser.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active or user.is_suspended:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User disabled")

    session = UserSession(
        user_id=user.id,
        token_jti="pending",
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    db.add(session)
    await db.flush()
    token, jti, expires_at = create_access_token(user.id, session.id, user.role.value, user.tenant_id)
    session.token_jti = jti
    await write_audit_event(
        db,
        tenant_id=user.tenant_id,
        actor_type="user",
        actor_id=user.id,
        action="auth.login",
        resource_type="session",
        resource_id=session.id,
    )
    await db.commit()
    return TokenResponse(access_token=token, session_id=session.id, expires_at=expires_at)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    auth = request.headers.get("authorization", "")
    token_payload = auth.split(" ", 1)[1]
    from app.core.security import decode_access_token  # noqa: PLC0415

    payload = decode_access_token(token_payload)
    session = await db.get(UserSession, payload["sid"])
    if session:
        session.is_revoked = True
        session.revoked_at = datetime.now(UTC)
        await request.app.state.redis.sadd("revoked_sessions", session.id)
        await write_audit_event(
            db,
            tenant_id=user.tenant_id,
            actor_type="user",
            actor_id=user.id,
            action="auth.logout",
            resource_type="session",
            resource_id=session.id,
        )
        await db.commit()
    return MessageResponse(message="Logged out")


@router.get("/me", response_model=MeResponse)
async def me(user: Annotated[TenantUser, Depends(get_current_user)]) -> MeResponse:
    return MeResponse.model_validate(user)

