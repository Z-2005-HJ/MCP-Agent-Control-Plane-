from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.entities import ApprovalStatus, PolicyDecision, Role, RunStatus, ToolAccessMode, ToolRiskLevel


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(APIModel):
    message: str


class TokenResponse(APIModel):
    access_token: str
    token_type: str = "bearer"
    session_id: str
    expires_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class MeResponse(APIModel):
    id: str
    tenant_id: str
    email: EmailStr
    full_name: str
    role: Role


class TenantCreate(BaseModel):
    name: str
    slug: str


class TenantRead(APIModel):
    id: str
    name: str
    slug: str
    status: str
    created_at: datetime


class TenantUserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: Role = Role.viewer


class TenantUserRead(APIModel):
    id: str
    tenant_id: str
    email: EmailStr
    full_name: str
    role: Role
    is_active: bool
    is_suspended: bool
    created_at: datetime


class UserRoleUpdate(BaseModel):
    role: Role


class PasswordResetRequest(BaseModel):
    new_password: str


class SessionRead(APIModel):
    id: str
    user_id: str
    token_jti: str
    is_revoked: bool
    created_at: datetime
    revoked_at: datetime | None = None


class APIKeyCreate(BaseModel):
    label: str
    scopes: list[str] = Field(default_factory=lambda: ["ingest:runs", "ingest:traces"])


class APIKeyCreateResponse(APIModel):
    id: str
    label: str
    prefix: str
    scopes: list[str]
    raw_key: str


class APIKeyRead(APIModel):
    id: str
    tenant_id: str
    label: str
    prefix: str
    scopes: list[str]
    is_revoked: bool
    created_at: datetime


class QuotaRead(APIModel):
    id: str
    tenant_id: str
    monthly_run_limit: int
    monthly_token_limit: int
    monthly_budget_limit: float
    used_runs: int
    used_tokens: int
    used_budget: float


class AuditEventRead(APIModel):
    id: str
    tenant_id: str | None
    actor_type: str
    actor_id: str | None
    action: str
    resource_type: str
    resource_id: str | None
    status: str
    event_metadata: dict[str, Any]
    created_at: datetime


class AgentAppCreate(BaseModel):
    name: str
    slug: str
    owner: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class AgentAppRead(APIModel):
    id: str
    tenant_id: str
    name: str
    slug: str
    owner: str
    status: str
    metadata_json: dict[str, Any]
    created_at: datetime


class MCPToolCreate(BaseModel):
    name: str
    tool_server: str
    category: str
    risk_level: ToolRiskLevel = ToolRiskLevel.medium
    access_mode: ToolAccessMode = ToolAccessMode.read_only
    disabled: bool = False
    deprecated: bool = False
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    tenant_id: str | None = None


class MCPToolRead(APIModel):
    id: str
    tenant_id: str | None
    name: str
    tool_server: str
    category: str
    risk_level: ToolRiskLevel
    access_mode: ToolAccessMode
    disabled: bool
    deprecated: bool
    metadata_json: dict[str, Any]
    created_at: datetime


class MCPToolPolicyCreate(BaseModel):
    tool_id: str
    tenant_id: str | None = None
    agent_app_id: str | None = None
    decision: PolicyDecision = PolicyDecision.allow
    scope: str = "default"
    approval_required: bool = False
    enabled: bool = True
    reason: str | None = None


class MCPToolPolicyRead(APIModel):
    id: str
    tenant_id: str | None
    agent_app_id: str | None
    tool_id: str
    decision: PolicyDecision
    scope: str
    approval_required: bool
    enabled: bool
    reason: str | None
    created_at: datetime


class ModelEndpointCreate(BaseModel):
    provider: str
    model_name: str
    base_url: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    tenant_id: str | None = None


class ModelEndpointRead(APIModel):
    id: str
    tenant_id: str | None
    provider: str
    model_name: str
    base_url: str
    metadata_json: dict[str, Any]
    enabled: bool
    created_at: datetime


class ModelPolicyCreate(BaseModel):
    name: str
    tenant_id: str | None = None
    max_input_tokens: int = 16000
    max_output_tokens: int = 4000
    max_cost_per_run: float = 5.0
    allow_fallback: bool = True


class ModelPolicyRead(APIModel):
    id: str
    tenant_id: str | None
    name: str
    max_input_tokens: int
    max_output_tokens: int
    max_cost_per_run: float
    allow_fallback: bool
    enabled: bool
    created_at: datetime


class RoutingRuleCreate(BaseModel):
    route_key: str
    primary_endpoint_id: str
    fallback_endpoint_id: str | None = None
    model_policy_id: str | None = None
    tenant_id: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class RoutingRuleRead(APIModel):
    id: str
    tenant_id: str | None
    model_policy_id: str | None
    route_key: str
    primary_endpoint_id: str
    fallback_endpoint_id: str | None
    enabled: bool
    metadata_json: dict[str, Any]
    created_at: datetime


class RunIngest(BaseModel):
    tenant_id: str
    app_id: str | None = None
    external_run_id: str
    status: RunStatus = RunStatus.received
    started_at: datetime | None = None
    ended_at: datetime | None = None
    run_metadata: dict[str, Any] = Field(default_factory=dict)
    total_tokens: int = 0
    total_cost: float = 0.0
    approval_status: str = "not_required"


class TraceIngest(BaseModel):
    id: str | None = None
    run_id: str
    tenant_id: str
    trace_name: str
    root_span_id: str | None = None
    trace_metadata: dict[str, Any] = Field(default_factory=dict)


class SpanIngest(BaseModel):
    id: str | None = None
    trace_id: str
    run_id: str
    parent_span_id: str | None = None
    name: str
    span_type: str
    status: str = "ok"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    span_metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCallIngest(BaseModel):
    tenant_id: str
    app_id: str | None = None
    run_id: str
    trace_id: str
    span_id: str | None = None
    tool_id: str | None = None
    tool_name: str
    tool_server: str
    tool_input_summary: str
    status: str = "received"
    latency_ms: int = 0
    error_type: str | None = None
    actor_type: str = "app"
    actor_id: str | None = None


class ModelCallIngest(BaseModel):
    tenant_id: str
    app_id: str | None = None
    run_id: str
    trace_id: str
    span_id: str | None = None
    endpoint_id: str | None = None
    policy_id: str | None = None
    routing_rule_id: str | None = None
    model_name: str
    provider: str
    status: str = "received"
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost: float = 0.0
    latency_ms: int = 0
    fallback_used: bool = False
    routing_metadata: dict[str, Any] = Field(default_factory=dict)


class BatchIngest(BaseModel):
    runs: list[RunIngest] = Field(default_factory=list)
    traces: list[TraceIngest] = Field(default_factory=list)
    spans: list[SpanIngest] = Field(default_factory=list)
    tool_calls: list[ToolCallIngest] = Field(default_factory=list)
    model_calls: list[ModelCallIngest] = Field(default_factory=list)


class RunRead(APIModel):
    id: str
    tenant_id: str
    app_id: str | None
    external_run_id: str
    status: RunStatus
    started_at: datetime | None
    ended_at: datetime | None
    run_metadata: dict[str, Any]
    total_tokens: int
    total_cost: float
    approval_status: str
    created_at: datetime


class TraceRead(APIModel):
    id: str
    run_id: str
    tenant_id: str
    trace_name: str
    root_span_id: str | None
    trace_metadata: dict[str, Any]
    created_at: datetime


class SpanRead(APIModel):
    id: str
    trace_id: str
    run_id: str
    parent_span_id: str | None
    name: str
    span_type: str
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    span_metadata: dict[str, Any]


class ToolCallRead(APIModel):
    id: str
    tenant_id: str
    app_id: str | None
    run_id: str
    trace_id: str
    span_id: str | None
    tool_id: str | None
    tool_name: str
    tool_server: str
    tool_input_summary: str
    status: str
    latency_ms: int
    error_type: str | None
    approval_status: str
    policy_decision: str
    actor_type: str
    actor_id: str | None
    created_at: datetime


class ModelCallRead(APIModel):
    id: str
    tenant_id: str
    app_id: str | None
    run_id: str
    trace_id: str
    span_id: str | None
    endpoint_id: str | None
    policy_id: str | None
    routing_rule_id: str | None
    model_name: str
    provider: str
    status: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: float
    latency_ms: int
    fallback_used: bool
    routing_metadata: dict[str, Any]
    created_at: datetime


class ApprovalRead(APIModel):
    id: str
    tenant_id: str
    app_id: str | None
    tool_call_id: str | None
    approval_type: str
    status: ApprovalStatus
    requested_by: str
    reviewed_by: str | None
    reason: str | None
    created_at: datetime
    reviewed_at: datetime | None


class ApprovalDecisionRequest(BaseModel):
    reason: str | None = None


class EvalRunCreate(BaseModel):
    tenant_id: str
    run_id: str
    evaluator: str = "heuristic-runtime-evaluator"


class EvalRunRead(APIModel):
    id: str
    tenant_id: str
    run_id: str
    evaluator: str
    status: str
    created_at: datetime


class EvalResultRead(APIModel):
    id: str
    eval_run_id: str
    run_id: str
    score: float
    verdict: str
    summary: str
    result_metadata: dict[str, Any]
    created_at: datetime


class BadCaseCreate(BaseModel):
    tenant_id: str
    run_id: str
    severity: str
    category: str
    description: str
    owner: str | None = None


class BadCaseRead(APIModel):
    id: str
    tenant_id: str
    run_id: str
    severity: str
    category: str
    description: str
    owner: str | None
    created_at: datetime


class ConfigApprovalCreate(BaseModel):
    tenant_id: str | None = None
    change_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    requested_by: str


class ConfigApprovalRead(APIModel):
    id: str
    tenant_id: str | None
    change_type: str
    payload: dict[str, Any]
    status: ApprovalStatus
    requested_by: str
    reviewed_by: str | None
    created_at: datetime
    reviewed_at: datetime | None


class OpsStatus(APIModel):
    app_name: str
    env: str
    mode: str
    db: str
    redis: str
    pending_approvals: int
    pending_config_approvals: int
    recent_failed_tool_calls: int
