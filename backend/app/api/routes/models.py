from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.release_gate import require_release_gate
from app.db.session import get_db
from app.models.entities import ModelEndpoint, ModelPolicy, RoutingRule, TenantUser
from app.schemas.api import (
    MessageResponse,
    ModelEndpointCreate,
    ModelEndpointRead,
    ModelPolicyCreate,
    ModelPolicyRead,
    RoutingRuleCreate,
    RoutingRuleRead,
)
from app.services.audit import write_audit_event

router = APIRouter()


@router.post("/endpoints", response_model=ModelEndpointRead)
async def create_endpoint(
    payload: ModelEndpointCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ModelEndpointRead:
    endpoint = ModelEndpoint(**payload.model_dump())
    db.add(endpoint)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="model_endpoint.create", resource_type="model_endpoint", resource_id=endpoint.id)
    await db.commit()
    await db.refresh(endpoint)
    return ModelEndpointRead.model_validate(endpoint)


@router.get("/endpoints", response_model=list[ModelEndpointRead])
async def list_endpoints(
    _: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ModelEndpointRead]:
    items = await db.scalars(select(ModelEndpoint).order_by(ModelEndpoint.created_at.desc()))
    return [ModelEndpointRead.model_validate(item) for item in items]


@router.post("/policies", response_model=ModelPolicyRead, dependencies=[Depends(require_release_gate)])
async def create_policy(
    payload: ModelPolicyCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ModelPolicyRead:
    policy = ModelPolicy(**payload.model_dump())
    db.add(policy)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="model_policy.create", resource_type="model_policy", resource_id=policy.id)
    await db.commit()
    await db.refresh(policy)
    return ModelPolicyRead.model_validate(policy)


@router.get("/policies", response_model=list[ModelPolicyRead])
async def list_policies(
    _: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ModelPolicyRead]:
    items = await db.scalars(select(ModelPolicy).order_by(ModelPolicy.created_at.desc()))
    return [ModelPolicyRead.model_validate(item) for item in items]


@router.post("/routing-rules", response_model=RoutingRuleRead, dependencies=[Depends(require_release_gate)])
async def create_routing_rule(
    payload: RoutingRuleCreate,
    user: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RoutingRuleRead:
    rule = RoutingRule(**payload.model_dump())
    db.add(rule)
    await write_audit_event(db, tenant_id=user.tenant_id, actor_type="user", actor_id=user.id, action="routing_rule.create", resource_type="routing_rule", resource_id=rule.id)
    await db.commit()
    await db.refresh(rule)
    return RoutingRuleRead.model_validate(rule)


@router.get("/routing-rules", response_model=list[RoutingRuleRead])
async def list_routing_rules(
    _: Annotated[TenantUser, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[RoutingRuleRead]:
    items = await db.scalars(select(RoutingRule).order_by(RoutingRule.created_at.desc()))
    return [RoutingRuleRead.model_validate(item) for item in items]

