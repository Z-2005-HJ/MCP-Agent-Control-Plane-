from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_role
from app.core.config import get_settings
from app.db.session import get_db, get_redis
from app.models.entities import Approval, ApprovalStatus, ConfigApproval, Role, ToolCall
from app.schemas.api import OpsStatus

router = APIRouter()
settings = get_settings()


@router.get("/ops/status", response_model=OpsStatus)
async def ops_status(
    _: Annotated[object, Depends(require_role(Role.admin, Role.operator, Role.viewer))],
    db: Annotated[AsyncSession, Depends(get_db)],
    redis=Depends(get_redis),
) -> OpsStatus:
    pending_approvals = await db.scalar(
        select(func.count()).select_from(Approval).where(Approval.status == ApprovalStatus.pending)
    )
    pending_config_approvals = await db.scalar(
        select(func.count()).select_from(ConfigApproval).where(ConfigApproval.status == ApprovalStatus.pending)
    )
    recent_failed_tool_calls = await db.scalar(
        select(func.count()).select_from(ToolCall).where(ToolCall.status.in_(["failed", "denied"]))
    )
    await redis.ping()
    return OpsStatus(
        app_name=settings.app_name,
        env=settings.app_env,
        mode=settings.app_operations_mode,
        db="ok",
        redis="ok",
        pending_approvals=pending_approvals or 0,
        pending_config_approvals=pending_config_approvals or 0,
        recent_failed_tool_calls=recent_failed_tool_calls or 0,
    )

