from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.core.security import generate_api_key, hash_password
from app.db.session import get_db
from app.models.entities import APIKey, Quota, Role, Tenant, TenantUser
from app.schemas.api import (
    APIKeyCreate,
    APIKeyCreateResponse,
    AuditEventRead,
    TenantCreate,
    TenantRead,
    TenantUserCreate,
    TenantUserRead,
)
from app.services.audit import write_audit_event

router = APIRouter()


@router.post("/tenants", response_model=TenantRead)
async def create_tenant(
    payload: TenantCreate,
    admin: Annotated[TenantUser, Depends(require_role(Role.admin))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TenantRead:
    tenant = Tenant(name=payload.name, slug=payload.slug)
    db.add(tenant)
    await db.flush()
    db.add(Quota(tenant_id=tenant.id))
    await write_audit_event(
        db,
        tenant_id=tenant.id,
        actor_type="user",
        actor_id=admin.id,
        action="tenant.create",
        resource_type="tenant",
        resource_id=tenant.id,
    )
    await db.commit()
    await db.refresh(tenant)
    return TenantRead.model_validate(tenant)


@router.get("/tenants", response_model=list[TenantRead])
async def list_tenants(
    _: Annotated[TenantUser, Depends(require_role(Role.admin))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[TenantRead]:
    return [TenantRead.model_validate(item) for item in (await db.scalars(select(Tenant).order_by(Tenant.created_at.desc())))]


@router.post("/tenants/{tenant_id}/users", response_model=TenantUserRead)
async def create_tenant_user(
    tenant_id: str,
    payload: TenantUserCreate,
    admin: Annotated[TenantUser, Depends(require_role(Role.admin))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TenantUserRead:
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    user = TenantUser(
        tenant_id=tenant_id,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    await write_audit_event(
        db,
        tenant_id=tenant_id,
        actor_type="user",
        actor_id=admin.id,
        action="tenant_user.create",
        resource_type="tenant_user",
        resource_id=user.id,
    )
    await db.commit()
    await db.refresh(user)
    return TenantUserRead.model_validate(user)


@router.post("/tenants/{tenant_id}/keys", response_model=APIKeyCreateResponse)
async def create_tenant_key(
    tenant_id: str,
    payload: APIKeyCreate,
    admin: Annotated[TenantUser, Depends(require_role(Role.admin))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> APIKeyCreateResponse:
    raw_key, hashed, prefix = generate_api_key()
    api_key = APIKey(tenant_id=tenant_id, label=payload.label, hashed_key=hashed, prefix=prefix, scopes=payload.scopes)
    db.add(api_key)
    await write_audit_event(
        db,
        tenant_id=tenant_id,
        actor_type="user",
        actor_id=admin.id,
        action="api_key.create",
        resource_type="api_key",
        resource_id=api_key.id,
    )
    await db.commit()
    return APIKeyCreateResponse(id=api_key.id, label=api_key.label, prefix=prefix, scopes=payload.scopes, raw_key=raw_key)


@router.get("/audit-events", response_model=list[AuditEventRead])
async def list_audit_events(
    _: Annotated[TenantUser, Depends(require_role(Role.admin))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[AuditEventRead]:
    from app.models.entities import AuditEvent  # noqa: PLC0415

    events = await db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(200))
    return [AuditEventRead.model_validate(item) for item in events]

