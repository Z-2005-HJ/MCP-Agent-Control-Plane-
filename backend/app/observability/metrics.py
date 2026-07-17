from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

from app.core.config import get_settings

settings = get_settings()

HTTP_REQUESTS = Counter(
    f"{settings.metrics_namespace}_http_requests_total",
    "HTTP requests processed.",
    ["method", "path", "status"],
)
HTTP_LATENCY = Histogram(
    f"{settings.metrics_namespace}_http_request_latency_seconds",
    "HTTP request latency.",
    ["method", "path"],
)
INGEST_EVENTS = Counter(
    f"{settings.metrics_namespace}_ingest_events_total",
    "Ingestion events received.",
    ["entity"],
)
MCP_TOOL_CALLS = Counter(
    f"{settings.metrics_namespace}_mcp_tool_calls_total",
    "MCP tool calls recorded.",
    ["status", "decision"],
)
MCP_TOOL_CALL_FAILURES = Counter(
    f"{settings.metrics_namespace}_mcp_tool_call_failures_total",
    "Failed MCP tool calls.",
    ["error_type"],
)
APPROVAL_EVENTS = Counter(
    f"{settings.metrics_namespace}_approvals_total",
    "Approval events.",
    ["status"],
)
MODEL_CALLS = Counter(
    f"{settings.metrics_namespace}_model_calls_total",
    "Model calls recorded.",
    ["status", "provider"],
)
TOKEN_USAGE = Counter(
    f"{settings.metrics_namespace}_token_usage_total",
    "Token usage recorded.",
    ["kind"],
)
BUDGET_EVENTS = Counter(
    f"{settings.metrics_namespace}_budget_events_total",
    "Budget events recorded.",
    ["event_type"],
)
AUDIT_EVENTS = Counter(
    f"{settings.metrics_namespace}_audit_events_total",
    "Audit events recorded.",
    ["action"],
)
EVAL_RUNS = Counter(
    f"{settings.metrics_namespace}_eval_runs_total",
    "Evaluation runs created.",
    ["status"],
)
BAD_CASES = Counter(
    f"{settings.metrics_namespace}_bad_cases_total",
    "Bad cases created.",
    ["severity"],
)


def render_metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

