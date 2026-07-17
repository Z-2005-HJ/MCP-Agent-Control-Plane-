from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.core.security import hash_password
from app.db.session import get_db
from app.models.entities import APIKey, AuditEvent, Quota, Role, TenantUser, UserSession
from app.schemas.api import (
    APIKeyRead,
    AuditEventRead,
    MeResponse,
    MessageResponse,
    PasswordResetRequest,
    QuotaRead,
    SessionRead,
    TenantUserRead,
    UserRoleUpdate,
)
from app.services.audit import write_audit_event

router = APIRouter()


@router.get("/users", response_model=list[TenantUserRead])
async def list_users(
    user: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator, Role.viewer))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[TenantUserRead]:
    items = await db.scalars(select(TenantUser).where(TenantUser.tenant_id == user.tenant_id))
    return [TenantUserRead.model_validate(item) for item in items]


@router.post("/users/{user_id}/role", response_model=TenantUserRead)
async def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    actor: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TenantUserRead:
    user = await db.get(TenantUser, user_id)
    if user is None or user.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = payload.role
    await write_audit_event(
        db,
        tenant_id=actor.tenant_id,
        actor_type="user",
        actor_id=actor.id,
        action="tenant_user.role_update",
        resource_type="tenant_user",
        resource_id=user.id,
    )
    await db.commit()
    return TenantUserRead.model_validate(user)


@router.post("/users/{user_id}/suspend", response_model=MessageResponse)
async def suspend_user(
    user_id: str,
    actor: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    user = await db.get(TenantUser, user_id)
    if user is None or user.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_suspended = True
    await write_audit_event(db, tenant_id=actor.tenant_id, actor_type="user", actor_id=actor.id, action="tenant_user.suspend", resource_type="tenant_user", resource_id=user.id)
    await db.commit()
    return MessageResponse(message="User suspended")


@router.post("/users/{user_id}/activate", response_model=MessageResponse)
async def activate_user(
    user_id: str,
    actor: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    user = await db.get(TenantUser, user_id)
    if user is None or user.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_suspended = False
    user.is_active = True
    await write_audit_event(db, tenant_id=actor.tenant_id, actor_type="user", actor_id=actor.id, action="tenant_user.activate", resource_type="tenant_user", resource_id=user.id)
    await db.commit()
    return MessageResponse(message="User activated")


@router.post("/users/{user_id}/password-reset", response_model=MessageResponse)
async def reset_password(
    user_id: str,
    payload: PasswordResetRequest,
    actor: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    user = await db.get(TenantUser, user_id)
    if user is None or user.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    await write_audit_event(db, tenant_id=actor.tenant_id, actor_type="user", actor_id=actor.id, action="tenant_user.password_reset", resource_type="tenant_user", resource_id=user.id)
    await db.commit()
    return MessageResponse(message="Password reset")


@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[SessionRead]:
    sessions = await db.scalars(
        select(UserSession)
        .join(TenantUser, TenantUser.id == UserSession.user_id)
        .where(TenantUser.tenant_id == user.tenant_id)
        .order_by(UserSession.created_at.desc())
    )
    return [SessionRead.model_validate(item) for item in sessions]


@router.post("/sessions/{session_id}/revoke", response_model=MessageResponse)
async def revoke_session(
    session_id: str,
    actor: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    session_obj = await db.get(UserSession, session_id)
    if session_obj is None:
        raise HTTPException(status_code=404, detail="Session not found")
    user = await db.get(TenantUser, session_obj.user_id)
    if user is None or user.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="Session not found")
    session_obj.is_revoked = True
    session_obj.revoked_at = datetime.now(UTC)
    await write_audit_event(db, tenant_id=actor.tenant_id, actor_type="user", actor_id=actor.id, action="session.revoke", resource_type="session", resource_id=session_obj.id)
    await db.commit()
    return MessageResponse(message="Session revoked")


@router.get("/api-keys", response_model=list[APIKeyRead])
async def list_api_keys(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[APIKeyRead]:
    keys = await db.scalars(select(APIKey).where(APIKey.tenant_id == user.tenant_id))
    return [APIKeyRead.model_validate(item) for item in keys]


@router.post("/api-keys/{key_id}/revoke", response_model=MessageResponse)
async def revoke_api_key(
    key_id: str,
    actor: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    api_key = await db.get(APIKey, key_id)
    if api_key is None or api_key.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="API key not found")
    api_key.is_revoked = True
    api_key.revoked_at = datetime.now(UTC)
    await write_audit_event(db, tenant_id=actor.tenant_id, actor_type="user", actor_id=actor.id, action="api_key.revoke", resource_type="api_key", resource_id=api_key.id)
    await db.commit()
    return MessageResponse(message="API key revoked")


@router.get("/quota", response_model=QuotaRead)
async def get_quota(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> QuotaRead:
    quota = await db.scalar(select(Quota).where(Quota.tenant_id == user.tenant_id))
    if quota is None:
        raise HTTPException(status_code=404, detail="Quota not found")
    return QuotaRead.model_validate(quota)


@router.get("/audit-events", response_model=list[AuditEventRead])
async def tenant_audit_events(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[AuditEventRead]:
    items = await db.scalars(
        select(AuditEvent).where(AuditEvent.tenant_id == user.tenant_id).order_by(AuditEvent.created_at.desc()).limit(200)
    )
    return [AuditEventRead.model_validate(item) for item in items]

