from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import ApprovalStatus, ConfigApproval, TenantUser

settings = get_settings()


async def require_release_gate(
    request: Request,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    x_release_approval_id: Annotated[str | None, Header()] = None,
) -> TenantUser:
    if not settings.release_gate_enforced:
        return user
    if not any(request.url.path.startswith(prefix) for prefix in settings.release_gate_paths):
        return user
    if not x_release_approval_id:
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Release gate approval required")
    approval = await db.scalar(select(ConfigApproval).where(ConfigApproval.id == x_release_approval_id))
    if approval is None or approval.status != ApprovalStatus.approved:
        raise HTTPException(status_code=status.HTTP_412_PRECONDITION_FAILED, detail="Invalid release gate approval")
    return user
