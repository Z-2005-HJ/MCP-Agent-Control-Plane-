from sqlalchemy import and_, case, desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import MCPTool, MCPToolPolicy, PolicyDecision


async def resolve_tool(session: AsyncSession, tool_id: str | None, tool_name: str, tool_server: str) -> MCPTool | None:
    if tool_id:
        return await session.get(MCPTool, tool_id)
    return await session.scalar(
        select(MCPTool).where(MCPTool.name == tool_name, MCPTool.tool_server == tool_server).limit(1)
    )


async def evaluate_tool_policy(
    session: AsyncSession,
    *,
    tenant_id: str,
    app_id: str | None,
    tool: MCPTool | None,
) -> tuple[str, bool, str | None]:
    if tool is None:
        return PolicyDecision.allow.value, False, "tool_not_registered"
    if tool.disabled:
        return PolicyDecision.deny.value, False, "tool_disabled"

    specificity = case(
        (and_(MCPToolPolicy.tenant_id.is_not(None), MCPToolPolicy.agent_app_id.is_not(None)), 3),
        (MCPToolPolicy.tenant_id.is_not(None), 2),
        else_=1,
    )
    stmt = (
        select(MCPToolPolicy)
        .where(
            MCPToolPolicy.tool_id == tool.id,
            MCPToolPolicy.enabled.is_(True),
            or_(MCPToolPolicy.tenant_id == tenant_id, MCPToolPolicy.tenant_id.is_(None)),
            or_(MCPToolPolicy.agent_app_id == app_id, MCPToolPolicy.agent_app_id.is_(None)),
        )
        .order_by(desc(specificity))
        .limit(1)
    )
    policy = await session.scalar(stmt)
    if policy is None:
        if tool.access_mode.value == "privileged" or tool.risk_level.value in {"high", "critical"}:
            return PolicyDecision.require_approval.value, True, "risk_default"
        return PolicyDecision.allow.value, False, None

    if policy.approval_required or policy.decision == PolicyDecision.require_approval:
        return PolicyDecision.require_approval.value, True, policy.reason
    return policy.decision.value, False, policy.reason
