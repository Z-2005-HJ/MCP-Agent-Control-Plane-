from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.session import get_db
from app.models.entities import ModelCall, Run, Span, TenantUser, ToolCall, Trace
from app.schemas.api import ModelCallRead, RunRead, SpanRead, ToolCallRead, TraceRead

router = APIRouter()


@router.get("", response_model=list[RunRead])
async def list_runs(
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[RunRead]:
    items = await db.scalars(select(Run).where(Run.tenant_id == user.tenant_id).order_by(Run.created_at.desc()))
    return [RunRead.model_validate(item) for item in items]


@router.get("/{run_id}", response_model=RunRead)
async def get_run(
    run_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RunRead:
    run = await db.get(Run, run_id)
    if run is None or run.tenant_id != user.tenant_id:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunRead.model_validate(run)


@router.get("/{run_id}/trace", response_model=list[TraceRead])
async def get_run_trace(
    run_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[TraceRead]:
    items = await db.scalars(
        select(Trace).join(Run, Run.id == Trace.run_id).where(Trace.run_id == run_id, Run.tenant_id == user.tenant_id)
    )
    return [TraceRead.model_validate(item) for item in items]


@router.get("/{run_id}/spans", response_model=list[SpanRead])
async def get_run_spans(
    run_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[SpanRead]:
    items = await db.scalars(
        select(Span).join(Run, Run.id == Span.run_id).where(Span.run_id == run_id, Run.tenant_id == user.tenant_id)
    )
    return [SpanRead.model_validate(item) for item in items]


@router.get("/{run_id}/tool-calls", response_model=list[ToolCallRead])
async def get_run_tool_calls(
    run_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ToolCallRead]:
    items = await db.scalars(select(ToolCall).where(ToolCall.run_id == run_id, ToolCall.tenant_id == user.tenant_id))
    return [ToolCallRead.model_validate(item) for item in items]


@router.get("/{run_id}/model-calls", response_model=list[ModelCallRead])
async def get_run_model_calls(
    run_id: str,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ModelCallRead]:
    items = await db.scalars(select(ModelCall).where(ModelCall.run_id == run_id, ModelCall.tenant_id == user.tenant_id))
    return [ModelCallRead.model_validate(item) for item in items]

