from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.session import get_db
from app.models.entities import AgentApp, TenantUser
from app.schemas.api import AgentAppCreate, AgentAppRead, MessageResponse
from app.services.audit import write_audit_event

router = APIRouter()


@router.post("", response_model=AgentAppRead)
async def create_agent_app(
    payload: AgentAppCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AgentAppRead:
    app = AgentApp(tenant_id=user.tenant_id, **payload.model_dump())
    db.add(app)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="agent_app.create", resource_type="agent_app", resource_id=app.id)
    await db.commit()
    await db.refresh(app)
    return AgentAppRead.model_validate(app)


@router.get("", response_model=list[AgentAppRead])
async def list_agent_apps(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[AgentAppRead]:
    items = await db.scalars(select(AgentApp).where(AgentApp.tenant_id == user.tenant_id))
    return [AgentAppRead.model_validate(item) for item in items]


@router.get("/{app_id}", response_model=AgentAppRead)
async def get_agent_app(
    app_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AgentAppRead:
    app = await db.get(AgentApp, app_id)
    if app is None or app.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Agent app not found")
    return AgentAppRead.model_validate(app)


@router.post("/{app_id}/enable", response_model=MessageResponse)
async def enable_agent_app(
    app_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    app = await db.get(AgentApp, app_id)
    if app is None or app.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Agent app not found")
    app.status = "enabled"
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="agent_app.enable", resource_type="agent_app", resource_id=app.id)
    await db.commit()
    return MessageResponse(message="Agent app enabled")


@router.post("/{app_id}/disable", response_model=MessageResponse)
async def disable_agent_app(
    app_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    app = await db.get(AgentApp, app_id)
    if app is None or app.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Agent app not found")
    app.status = "disabled"
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="agent_app.disable", resource_type="agent_app", resource_id=app.id)
    await db.commit()
    return MessageResponse(message="Agent app disabled")

