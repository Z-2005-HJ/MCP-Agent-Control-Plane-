from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.db.session import get_db, get_redis
from app.models.entities import BadCase, ConfigApproval, EvalRun, Role, TenantUser
from app.observability.metrics import APPROVAL_EVENTS, BAD_CASES
from app.schemas.api import (
    ApprovalDecisionRequest,
    BadCaseCreate,
    BadCaseRead,
    ConfigApprovalCreate,
    ConfigApprovalRead,
    EvalResultRead,
    EvalRunCreate,
    EvalRunRead,
    MessageResponse,
)
from app.services.audit import write_audit_event
from app.services.evals import enqueue_eval

router = APIRouter()


@router.post("/eval/runs", response_model=EvalRunRead)
async def create_eval_run(
    payload: EvalRunCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    redis=Depends(get_redis),
) -> EvalRunRead:
    eval_run = EvalRun(**payload.model_dump())
    db.add(eval_run)
    await db.flush()
    await enqueue_eval(redis, eval_run)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="eval_run.create", resource_type="eval_run", resource_id=eval_run.id)
    await db.commit()
    await db.refresh(eval_run)
    return EvalRunRead.model_validate(eval_run)


@router.get("/eval/runs", response_model=list[EvalRunRead])
async def list_eval_runs(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[EvalRunRead]:
    items = await db.scalars(select(EvalRun).where(EvalRun.tenant_id == user.tenant_id).order_by(EvalRun.created_at.desc()))
    return [EvalRunRead.model_validate(item) for item in items]


@router.get("/eval/results", response_model=list[EvalResultRead])
async def list_eval_results(
    _: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[EvalResultRead]:
    from app.models.entities import EvalResult  # noqa: PLC0415

    items = await db.scalars(select(EvalResult).order_by(EvalResult.created_at.desc()))
    return [EvalResultRead.model_validate(item) for item in items]


@router.post("/bad-cases", response_model=BadCaseRead)
async def create_bad_case(
    payload: BadCaseCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BadCaseRead:
    bad_case = BadCase(**payload.model_dump())
    db.add(bad_case)
    BAD_CASES.labels(payload.severity).inc()
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="bad_case.create", resource_type="bad_case", resource_id=bad_case.id)
    await db.commit()
    await db.refresh(bad_case)
    return BadCaseRead.model_validate(bad_case)


@router.get("/bad-cases", response_model=list[BadCaseRead])
async def list_bad_cases(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[BadCaseRead]:
    items = await db.scalars(select(BadCase).where(BadCase.tenant_id == user.tenant_id).order_by(BadCase.created_at.desc()))
    return [BadCaseRead.model_validate(item) for item in items]


@router.post("/admin/config-approvals", response_model=ConfigApprovalRead)
async def create_config_approval(
    payload: ConfigApprovalCreate,
    user: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ConfigApprovalRead:
    approval = ConfigApproval(**payload.model_dump())
    db.add(approval)
    APPROVAL_EVENTS.labels("pending").inc()
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="config_approval.create", resource_type="config_approval", resource_id=approval.id)
    await db.commit()
    await db.refresh(approval)
    return ConfigApprovalRead.model_validate(approval)


@router.get("/admin/config-approvals", response_model=list[ConfigApprovalRead])
async def list_config_approvals(
    _: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ConfigApprovalRead]:
    items = await db.scalars(select(ConfigApproval).order_by(ConfigApproval.created_at.desc()))
    return [ConfigApprovalRead.model_validate(item) for item in items]


@router.post("/admin/config-approvals/{approval_id}/approve", response_model=MessageResponse)
async def approve_config(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    user: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    approval = await db.get(ConfigApproval, approval_id)
    approval.status = "approved"
    approval.reviewed_by = user.id
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="config_approval.approve", resource_type="config_approval", resource_id=approval.id, event_metadata={"reason": payload.reason})
    await db.commit()
    return MessageResponse(message="Config approval approved")


@router.post("/admin/config-approvals/{approval_id}/reject", response_model=MessageResponse)
async def reject_config(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    user: Annotated[TenantUser, Depends(require_role(Role.admin, Role.operator))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    approval = await db.get(ConfigApproval, approval_id)
    approval.status = "rejected"
    approval.reviewed_by = user.id
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="config_approval.reject", resource_type="config_approval", resource_id=approval.id, event_metadata={"reason": payload.reason})
    await db.commit()
    return MessageResponse(message="Config approval rejected")
