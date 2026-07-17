from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import (
    Approval,
    ApprovalStatus,
    BudgetEvent,
    ModelCall,
    Quota,
    Run,
    Span,
    ToolCall,
    Trace,
)
from app.observability.metrics import (
    APPROVAL_EVENTS,
    BUDGET_EVENTS,
    INGEST_EVENTS,
    MCP_TOOL_CALL_FAILURES,
    MCP_TOOL_CALLS,
    MODEL_CALLS,
    TOKEN_USAGE,
)
from app.services.audit import write_audit_event
from app.services.policies import evaluate_tool_policy, resolve_tool


async def ingest_run(session: AsyncSession, payload) -> Run:
    run = Run(**payload.model_dump())
    session.add(run)
    await session.flush()
    await _update_quota(session, payload.tenant_id, run.total_tokens, run.total_cost, increment_runs=True)
    INGEST_EVENTS.labels("runs").inc()
    return run


async def ingest_trace(session: AsyncSession, payload) -> Trace:
    data = payload.model_dump(exclude_none=True)
    trace = Trace(**data)
    session.add(trace)
    INGEST_EVENTS.labels("traces").inc()
    return trace


async def ingest_span(session: AsyncSession, payload) -> Span:
    span = Span(**payload.model_dump(exclude_none=True))
    session.add(span)
    INGEST_EVENTS.labels("spans").inc()
    return span


async def ingest_tool_call(session: AsyncSession, payload) -> ToolCall:
    tool = await resolve_tool(session, payload.tool_id, payload.tool_name, payload.tool_server)
    decision, approval_required, reason = await evaluate_tool_policy(
        session, tenant_id=payload.tenant_id, app_id=payload.app_id, tool=tool
    )
    approval_status = "not_required"
    status = payload.status
    if decision == "deny":
        status = "denied"
    if approval_required:
        approval_status = ApprovalStatus.pending.value

    tool_call = ToolCall(
        **payload.model_dump(),
        tool_id=tool.id if tool else payload.tool_id,
        policy_decision=decision,
        approval_status=approval_status,
        status=status,
    )
    session.add(tool_call)
    await session.flush()

    if approval_required:
        approval = Approval(
            tenant_id=payload.tenant_id,
            app_id=payload.app_id,
            tool_call_id=tool_call.id,
            requested_by=payload.actor_id or payload.app_id or "system",
            reason=reason,
        )
        session.add(approval)
        APPROVAL_EVENTS.labels("pending").inc()

    MCP_TOOL_CALLS.labels(status, decision).inc()
    if payload.error_type:
        MCP_TOOL_CALL_FAILURES.labels(payload.error_type).inc()
    await write_audit_event(
        session,
        tenant_id=payload.tenant_id,
        actor_type=payload.actor_type,
        actor_id=payload.actor_id,
        action="tool_call.ingested",
        resource_type="tool_call",
        resource_id=tool_call.id,
        event_metadata={"policy_decision": decision, "approval_required": approval_required},
    )
    INGEST_EVENTS.labels("tool_calls").inc()
    return tool_call


async def ingest_model_call(session: AsyncSession, payload) -> ModelCall:
    model_call = ModelCall(**payload.model_dump())
    session.add(model_call)
    await _update_run_usage(session, payload.run_id, payload.total_tokens, payload.cost)
    await _update_quota(session, payload.tenant_id, payload.total_tokens, payload.cost)
    MODEL_CALLS.labels(payload.status, payload.provider).inc()
    TOKEN_USAGE.labels("prompt").inc(payload.prompt_tokens)
    TOKEN_USAGE.labels("completion").inc(payload.completion_tokens)
    INGEST_EVENTS.labels("model_calls").inc()
    return model_call


async def _update_run_usage(session: AsyncSession, run_id: str, total_tokens: int, cost: float) -> None:
    run = await session.get(Run, run_id)
    if run:
        run.total_tokens += total_tokens
        run.total_cost += cost
        session.add(
            BudgetEvent(
                tenant_id=run.tenant_id,
                run_id=run.id,
                event_type="model_call_cost",
                amount=cost,
                token_delta=total_tokens,
                metadata_json={"source": "model_call"},
            )
        )
        BUDGET_EVENTS.labels("model_call_cost").inc()


async def _update_quota(
    session: AsyncSession,
    tenant_id: str,
    token_delta: int,
    budget_delta: float,
    *,
    increment_runs: bool = False,
) -> None:
    quota = await session.scalar(select(Quota).where(Quota.tenant_id == tenant_id))
    if quota:
        quota.used_tokens += token_delta
        quota.used_budget += budget_delta
        if increment_runs:
            quota.used_runs += 1
    else:
        quota = Quota(
            tenant_id=tenant_id,
            used_tokens=token_delta,
            used_budget=budget_delta,
            used_runs=1 if increment_runs else 0,
        )
        session.add(quota)
