from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.release_gate import require_release_gate
from app.db.session import get_db
from app.models.entities import MCPTool, MCPToolPolicy, TenantUser
from app.schemas.api import MCPToolCreate, MCPToolPolicyCreate, MCPToolPolicyRead, MCPToolRead, MessageResponse
from app.services.audit import write_audit_event

router = APIRouter()


@router.post("/tools", response_model=MCPToolRead)
async def create_tool(
    payload: MCPToolCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MCPToolRead:
    tool = MCPTool(**payload.model_dump())
    db.add(tool)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="mcp_tool.create", resource_type="mcp_tool", resource_id=tool.id)
    await db.commit()
    await db.refresh(tool)
    return MCPToolRead.model_validate(tool)


@router.get("/tools", response_model=list[MCPToolRead])
async def list_tools(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[MCPToolRead]:
    items = await db.scalars(
        select(MCPTool).where((MCPTool.tenant_id == user.tenant_id) | (MCPTool.tenant_id.is_(None)))
    )
    return [MCPToolRead.model_validate(item) for item in items]


@router.get("/tools/{tool_id}", response_model=MCPToolRead)
async def get_tool(
    tool_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MCPToolRead:
    tool = await db.get(MCPTool, tool_id)
    if tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")
    return MCPToolRead.model_validate(tool)


@router.post("/tool-policies", response_model=MCPToolPolicyRead, dependencies=[Depends(require_release_gate)])
async def create_tool_policy(
    payload: MCPToolPolicyCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MCPToolPolicyRead:
    policy = MCPToolPolicy(**payload.model_dump())
    db.add(policy)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="mcp_tool_policy.create", resource_type="mcp_tool_policy", resource_id=policy.id)
    await db.commit()
    await db.refresh(policy)
    return MCPToolPolicyRead.model_validate(policy)


@router.get("/tool-policies", response_model=list[MCPToolPolicyRead])
async def list_tool_policies(
    _: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[MCPToolPolicyRead]:
    items = await db.scalars(select(MCPToolPolicy).order_by(MCPToolPolicy.created_at.desc()))
    return [MCPToolPolicyRead.model_validate(item) for item in items]


@router.post("/tool-policies/{policy_id}/enable", response_model=MessageResponse, dependencies=[Depends(require_release_gate)])
async def enable_tool_policy(
    policy_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    policy = await db.get(MCPToolPolicy, policy_id)
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    policy.enabled = True
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="mcp_tool_policy.enable", resource_type="mcp_tool_policy", resource_id=policy.id)
    await db.commit()
    return MessageResponse(message="Policy enabled")


@router.post("/tool-policies/{policy_id}/disable", response_model=MessageResponse, dependencies=[Depends(require_release_gate)])
async def disable_tool_policy(
    policy_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    policy = await db.get(MCPToolPolicy, policy_id)
    if policy is None:
        raise HTTPException(status_code=404, detail="Policy not found")
    policy.enabled = False
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="mcp_tool_policy.disable", resource_type="mcp_tool_policy", resource_id=policy.id)
    await db.commit()
    return MessageResponse(message="Policy disabled")

