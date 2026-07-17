from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.session import get_db
from app.models.entities import Approval, ApprovalStatus, TenantUser, ToolCall
from app.observability.metrics import APPROVAL_EVENTS
from app.schemas.api import ApprovalDecisionRequest, ApprovalRead, MessageResponse
from app.services.audit import write_audit_event

router = APIRouter()


@router.get("", response_model=list[ApprovalRead])
async def list_approvals(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ApprovalRead]:
    items = await db.scalars(select(Approval).where(Approval.tenant_id == user.tenant_id).order_by(Approval.created_at.desc()))
    return [ApprovalRead.model_validate(item) for item in items]


@router.post("/{approval_id}/approve", response_model=MessageResponse)
async def approve(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    approval = await db.get(Approval, approval_id)
    if approval is None or approval.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Approval not found")
    approval.status = ApprovalStatus.approved
    approval.reviewed_by = user.id
    approval.reason = payload.reason or approval.reason
    approval.reviewed_at = datetime.now(UTC)
    if approval.tool_call_id:
        tool_call = await db.get(ToolCall, approval.tool_call_id)
        if tool_call:
            tool_call.approval_status = ApprovalStatus.approved.value
            tool_call.status = "approved"
    APPROVAL_EVENTS.labels("approved").inc()
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="approval.approve", resource_type="approval", resource_id=approval.id)
    await db.commit()
    return MessageResponse(message="Approval granted")


@router.post("/{approval_id}/reject", response_model=MessageResponse)
async def reject(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    approval = await db.get(Approval, approval_id)
    if approval is None or approval.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Approval not found")
    approval.status = ApprovalStatus.rejected
    approval.reviewed_by = user.id
    approval.reason = payload.reason or approval.reason
    approval.reviewed_at = datetime.now(UTC)
    if approval.tool_call_id:
        tool_call = await db.get(ToolCall, approval.tool_call_id)
        if tool_call:
            tool_call.approval_status = ApprovalStatus.rejected.value
            tool_call.status = "rejected"
    APPROVAL_EVENTS.labels("rejected").inc()
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="approval.reject", resource_type="approval", resource_id=approval.id)
    await db.commit()
    return MessageResponse(message="Approval rejected")

