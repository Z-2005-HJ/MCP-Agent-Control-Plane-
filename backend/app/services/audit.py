from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AuditEvent
from app.observability.metrics import AUDIT_EVENTS


async def write_audit_event(
    session: AsyncSession,
    *,
    tenant_id: str | None,
    actor_type: str,
    actor_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None,
    status: str = "success",
    event_metadata: dict | None = None,
) -> AuditEvent:
    audit = AuditEvent(
        tenant_id=tenant_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        status=status,
        event_metadata=event_metadata or {},
    )
    session.add(audit)
    AUDIT_EVENTS.labels(action).inc()
    return audit
