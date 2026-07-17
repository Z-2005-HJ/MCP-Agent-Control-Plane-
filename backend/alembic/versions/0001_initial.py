"""Initial schema."""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


role = sa.Enum("admin", "operator", "viewer", name="role")
approvalstatus = sa.Enum("pending", "approved", "rejected", name="approvalstatus")
toolrisklevel = sa.Enum("low", "medium", "high", "critical", name="toolrisklevel")
toolaccessmode = sa.Enum("read_only", "write", "privileged", name="toolaccessmode")
policydecision = sa.Enum("allow", "deny", "require_approval", name="policydecision")
runstatus = sa.Enum("received", "running", "completed", "failed", "blocked", name="runstatus")


def upgrade() -> None:
    bind = op.get_bind()
    role.create(bind, checkfirst=True)
    approvalstatus.create(bind, checkfirst=True)
    toolrisklevel.create(bind, checkfirst=True)
    toolaccessmode.create(bind, checkfirst=True)
    policydecision.create(bind, checkfirst=True)
    runstatus.create(bind, checkfirst=True)

    op.create_table(
        "tenant",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False, unique=True),
        sa.Column("slug", sa.String(length=128), nullable=False, unique=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "tenantuser",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_suspended", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tenantuser_email", "tenantuser", ["email"])
    op.create_table(
        "usersession",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("tenantuser.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_jti", sa.String(length=64), nullable=False, unique=True),
        sa.Column("user_agent", sa.String(length=255)),
        sa.Column("ip_address", sa.String(length=64)),
        sa.Column("is_revoked", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_usersession_token_jti", "usersession", ["token_jti"])
    op.create_table(
        "apikey",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("hashed_key", sa.String(length=255), nullable=False, unique=True),
        sa.Column("prefix", sa.String(length=32), nullable=False),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("is_revoked", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_apikey_prefix", "apikey", ["prefix"])
    op.create_table(
        "quota",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("monthly_run_limit", sa.Integer(), nullable=False),
        sa.Column("monthly_token_limit", sa.Integer(), nullable=False),
        sa.Column("monthly_budget_limit", sa.Float(), nullable=False),
        sa.Column("used_runs", sa.Integer(), nullable=False),
        sa.Column("used_tokens", sa.Integer(), nullable=False),
        sa.Column("used_budget", sa.Float(), nullable=False),
    )
    op.create_table(
        "agentapp",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=128), nullable=False),
        sa.Column("owner", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_agent_app_tenant_slug"),
    )
    op.create_table(
        "agentappversion",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("release_notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "mcptool",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("tool_server", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=128), nullable=False),
        sa.Column("risk_level", toolrisklevel, nullable=False),
        sa.Column("access_mode", toolaccessmode, nullable=False),
        sa.Column("disabled", sa.Boolean(), nullable=False),
        sa.Column("deprecated", sa.Boolean(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_mcptool_name", "mcptool", ["name"])
    op.create_table(
        "mcptoolpolicy",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE")),
        sa.Column("agent_app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="CASCADE")),
        sa.Column("tool_id", sa.String(length=36), sa.ForeignKey("mcptool.id", ondelete="CASCADE"), nullable=False),
        sa.Column("decision", policydecision, nullable=False),
        sa.Column("scope", sa.String(length=128), nullable=False),
        sa.Column("approval_required", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "modelendpoint",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE")),
        sa.Column("provider", sa.String(length=128), nullable=False),
        sa.Column("model_name", sa.String(length=255), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "modelpolicy",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("max_input_tokens", sa.Integer(), nullable=False),
        sa.Column("max_output_tokens", sa.Integer(), nullable=False),
        sa.Column("max_cost_per_run", sa.Float(), nullable=False),
        sa.Column("allow_fallback", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "routingrule",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE")),
        sa.Column("model_policy_id", sa.String(length=36), sa.ForeignKey("modelpolicy.id", ondelete="SET NULL")),
        sa.Column("route_key", sa.String(length=255), nullable=False),
        sa.Column("primary_endpoint_id", sa.String(length=36), sa.ForeignKey("modelendpoint.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fallback_endpoint_id", sa.String(length=36), sa.ForeignKey("modelendpoint.id", ondelete="SET NULL")),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "secretmetadata",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="SET NULL")),
        sa.Column("scope", sa.String(length=128), nullable=False),
        sa.Column("key_name", sa.String(length=255), nullable=False),
        sa.Column("provider", sa.String(length=128), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "run",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="SET NULL")),
        sa.Column("external_run_id", sa.String(length=255), nullable=False),
        sa.Column("status", runstatus, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("run_metadata", sa.JSON(), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("total_cost", sa.Float(), nullable=False),
        sa.Column("approval_status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_run_external_run_id", "run", ["external_run_id"])
    op.create_table(
        "trace",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("trace_name", sa.String(length=255), nullable=False),
        sa.Column("root_span_id", sa.String(length=36)),
        sa.Column("trace_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "span",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("trace_id", sa.String(length=36), sa.ForeignKey("trace.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("parent_span_id", sa.String(length=36)),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("span_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("span_metadata", sa.JSON(), nullable=False),
    )
    op.create_table(
        "toolcall",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="SET NULL")),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("trace_id", sa.String(length=36), sa.ForeignKey("trace.id", ondelete="CASCADE"), nullable=False),
        sa.Column("span_id", sa.String(length=36), sa.ForeignKey("span.id", ondelete="SET NULL")),
        sa.Column("tool_id", sa.String(length=36), sa.ForeignKey("mcptool.id", ondelete="SET NULL")),
        sa.Column("tool_name", sa.String(length=255), nullable=False),
        sa.Column("tool_server", sa.String(length=255), nullable=False),
        sa.Column("tool_input_summary", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("error_type", sa.String(length=255)),
        sa.Column("approval_status", sa.String(length=64), nullable=False),
        sa.Column("policy_decision", sa.String(length=64), nullable=False),
        sa.Column("actor_type", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "modelcall",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="SET NULL")),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("trace_id", sa.String(length=36), sa.ForeignKey("trace.id", ondelete="CASCADE"), nullable=False),
        sa.Column("span_id", sa.String(length=36), sa.ForeignKey("span.id", ondelete="SET NULL")),
        sa.Column("endpoint_id", sa.String(length=36), sa.ForeignKey("modelendpoint.id", ondelete="SET NULL")),
        sa.Column("policy_id", sa.String(length=36), sa.ForeignKey("modelpolicy.id", ondelete="SET NULL")),
        sa.Column("routing_rule_id", sa.String(length=36), sa.ForeignKey("routingrule.id", ondelete="SET NULL")),
        sa.Column("model_name", sa.String(length=255), nullable=False),
        sa.Column("provider", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("cost", sa.Float(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("fallback_used", sa.Boolean(), nullable=False),
        sa.Column("routing_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "approval",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("app_id", sa.String(length=36), sa.ForeignKey("agentapp.id", ondelete="SET NULL")),
        sa.Column("tool_call_id", sa.String(length=36), sa.ForeignKey("toolcall.id", ondelete="SET NULL")),
        sa.Column("approval_type", sa.String(length=64), nullable=False),
        sa.Column("status", approvalstatus, nullable=False),
        sa.Column("requested_by", sa.String(length=255), nullable=False),
        sa.Column("reviewed_by", sa.String(length=255)),
        sa.Column("reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "budgetevent",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="SET NULL")),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("token_delta", sa.Integer(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "auditevent",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="SET NULL")),
        sa.Column("actor_type", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=255)),
        sa.Column("action", sa.String(length=255), nullable=False),
        sa.Column("resource_type", sa.String(length=128), nullable=False),
        sa.Column("resource_id", sa.String(length=255)),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("event_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "configapproval",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="SET NULL")),
        sa.Column("change_type", sa.String(length=128), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", approvalstatus, nullable=False),
        sa.Column("requested_by", sa.String(length=255), nullable=False),
        sa.Column("reviewed_by", sa.String(length=255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "evalrun",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evaluator", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "evalresult",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("eval_run_id", sa.String(length=36), sa.ForeignKey("evalrun.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("verdict", sa.String(length=128), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("result_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "badcase",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), sa.ForeignKey("tenant.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_id", sa.String(length=36), sa.ForeignKey("run.id", ondelete="CASCADE"), nullable=False),
        sa.Column("severity", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(length=255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for table in [
        "badcase",
        "evalresult",
        "evalrun",
        "configapproval",
        "auditevent",
        "budgetevent",
        "approval",
        "modelcall",
        "toolcall",
        "span",
        "trace",
        "run",
        "secretmetadata",
        "routingrule",
        "modelpolicy",
        "modelendpoint",
        "mcptoolpolicy",
        "mcptool",
        "agentappversion",
        "agentapp",
        "quota",
        "apikey",
        "usersession",
        "tenantuser",
        "tenant",
    ]:
        op.drop_table(table)

    bind = op.get_bind()
    runstatus.drop(bind, checkfirst=True)
    policydecision.drop(bind, checkfirst=True)
    toolaccessmode.drop(bind, checkfirst=True)
    toolrisklevel.drop(bind, checkfirst=True)
    approvalstatus.drop(bind, checkfirst=True)
    role.drop(bind, checkfirst=True)

