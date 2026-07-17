from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_ingest_context
from app.db.session import get_db
from app.schemas.api import (
    BatchIngest,
    MessageResponse,
    ModelCallIngest,
    RunIngest,
    SpanIngest,
    ToolCallIngest,
    TraceIngest,
)
from app.services.audit import write_audit_event
from app.services.ingestion import ingest_model_call, ingest_run, ingest_span, ingest_tool_call, ingest_trace

router = APIRouter()


def _validate_tenant(payload_tenant_id: str, ctx: dict) -> None:
    if ctx["tenant_id"] != payload_tenant_id:
        raise HTTPException(status_code=403, detail="Tenant mismatch")


@router.post("/runs", response_model=MessageResponse)
async def post_run(
    payload: RunIngest,
    ctx: Annotated[dict, Depends(get_ingest_context)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    _validate_tenant(payload.tenant_id, ctx)
    await ingest_run(db, payload)
    await write_audit_event(db, tenant_id=payload.tenant_id, actor_type=ctx["actor_type"], actor_id=ctx["actor_id"], action="run.ingested", resource_type="run", resource_id=payload.external_run_id)
    await db.commit()
    return MessageResponse(message="Run ingested")


@router.post("/traces", response_model=MessageResponse)
async def post_trace(
    payload: TraceIngest,
    ctx: Annotated[dict, Depends(get_ingest_context)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    _validate_tenant(payload.tenant_id, ctx)
    await ingest_trace(db, payload)
    await db.commit()
    return MessageResponse(message="Trace ingested")


@router.post("/spans", response_model=MessageResponse)
async def post_span(
    payload: SpanIngest,
    _: Annotated[dict, Depends(get_ingest_context)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    await ingest_span(db, payload)
    await db.commit()
    return MessageResponse(message="Span ingested")


@router.post("/tool-calls", response_model=MessageResponse)
async def post_tool_call(
    payload: ToolCallIngest,
    ctx: Annotated[dict, Depends(get_ingest_context)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    _validate_tenant(payload.tenant_id, ctx)
    await ingest_tool_call(db, payload)
    await db.commit()
    return MessageResponse(message="Tool call ingested")


@router.post("/model-calls", response_model=MessageResponse)
async def post_model_call(
    payload: ModelCallIngest,
    ctx: Annotated[dict, Depends(get_ingest_context)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    _validate_tenant(payload.tenant_id, ctx)
    await ingest_model_call(db, payload)
    await db.commit()
    return MessageResponse(message="Model call ingested")


@router.post("/batch", response_model=MessageResponse)
async def post_batch(
    payload: BatchIngest,
    ctx: Annotated[dict, Depends(get_ingest_context)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    for run in payload.runs:
        _validate_tenant(run.tenant_id, ctx)
        await ingest_run(db, run)
    for trace in payload.traces:
        _validate_tenant(trace.tenant_id, ctx)
        await ingest_trace(db, trace)
    for span in payload.spans:
        await ingest_span(db, span)
    for tool_call in payload.tool_calls:
        _validate_tenant(tool_call.tenant_id, ctx)
        await ingest_tool_call(db, tool_call)
    for model_call in payload.model_calls:
        _validate_tenant(model_call.tenant_id, ctx)
        await ingest_model_call(db, model_call)
    await db.commit()
    return MessageResponse(message="Batch ingested")

