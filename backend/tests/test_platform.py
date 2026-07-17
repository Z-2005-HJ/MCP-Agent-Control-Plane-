from app.core.release_gate import settings as release_gate_settings
from app.services.evals import process_eval_job

from .conftest import create_api_key, create_tenant, create_tenant_user, login


async def test_metrics_endpoint_accessible(client):
    response = await client.get("/metrics")
    assert response.status_code == 200
    assert "mcp_control_plane_http_requests_total" in response.text


async def test_auth_and_rbac(client):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token)
    user = await create_tenant_user(client, admin_token, tenant["id"])

    user_login = await client.post("/auth/login", json={"email": user["email"], "password": "AcmePass123!"})
    assert user_login.status_code == 200
    user_token = user_login.json()["access_token"]

    tenant_list = await client.get("/tenant/users", headers={"Authorization": f"Bearer {user_token}"})
    assert tenant_list.status_code == 200

    another_admin = await client.post(
        "/admin/tenants",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"name": "Blocked", "slug": "blocked"},
    )
    assert another_admin.status_code == 403


async def test_session_and_api_key_revoke(client):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token)
    user = await create_tenant_user(client, admin_token, tenant["id"], "revoke@acme.com")
    tenant_login = await client.post("/auth/login", json={"email": user["email"], "password": "AcmePass123!"})
    user_token = tenant_login.json()["access_token"]
    session_id = tenant_login.json()["session_id"]

    api_key = await create_api_key(client, admin_token, tenant["id"])
    key_list = await client.get("/tenant/api-keys", headers={"Authorization": f"Bearer {user_token}"})
    key_id = key_list.json()[0]["id"]
    revoke_key = await client.post(
        f"/tenant/api-keys/{key_id}/revoke",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert revoke_key.status_code == 200

    revoke_session = await client.post(
        f"/tenant/sessions/{session_id}/revoke",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert revoke_session.status_code == 200

    failed_ingest = await client.post(
        "/ingest/runs",
        headers={"X-API-Key": api_key},
        json={"tenant_id": tenant["id"], "external_run_id": "revoked-run", "status": "received"},
    )
    assert failed_ingest.status_code == 401


async def test_ingestion_and_query_end_to_end(client):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token, "Ingress", "ingress")
    await create_tenant_user(client, admin_token, tenant["id"], "ingress@acme.com")
    user_login = await client.post("/auth/login", json={"email": "ingress@acme.com", "password": "AcmePass123!"})
    tenant_token = user_login.json()["access_token"]
    app = await client.post(
        "/agent-apps",
        headers={"Authorization": f"Bearer {tenant_token}"},
        json={"name": "Support Agent", "slug": "support-agent", "owner": "support"},
    )
    app_id = app.json()["id"]
    api_key = await create_api_key(client, admin_token, tenant["id"])

    run_response = await client.post(
        "/ingest/runs",
        headers={"X-API-Key": api_key},
        json={
            "tenant_id": tenant["id"],
            "app_id": app_id,
            "external_run_id": "run-001",
            "status": "running",
            "run_metadata": {"environment": "prod"}
        },
    )
    assert run_response.status_code == 200

    runs = await client.get("/runs", headers={"Authorization": f"Bearer {tenant_token}"})
    run_id = runs.json()[0]["id"]

    trace = await client.post(
        "/ingest/traces",
        headers={"X-API-Key": api_key},
        json={"run_id": run_id, "tenant_id": tenant["id"], "trace_name": "root-trace", "trace_metadata": {"sdk": "demo"}},
    )
    assert trace.status_code == 200

    trace_list = await client.get(f"/runs/{run_id}/trace", headers={"Authorization": f"Bearer {tenant_token}"})
    trace_id = trace_list.json()[0]["id"]

    span = await client.post(
        "/ingest/spans",
        headers={"X-API-Key": api_key},
        json={"run_id": run_id, "trace_id": trace_id, "name": "plan", "span_type": "planner", "status": "ok"},
    )
    assert span.status_code == 200

    tool_call = await client.post(
        "/ingest/tool-calls",
        headers={"X-API-Key": api_key},
        json={
            "tenant_id": tenant["id"],
            "app_id": app_id,
            "run_id": run_id,
            "trace_id": trace_id,
            "tool_name": "filesystem.read_file",
            "tool_server": "workspace-mcp",
            "tool_input_summary": "Read /etc/config",
            "status": "completed"
        },
    )
    assert tool_call.status_code == 200

    model_call = await client.post(
        "/ingest/model-calls",
        headers={"X-API-Key": api_key},
        json={
            "tenant_id": tenant["id"],
            "app_id": app_id,
            "run_id": run_id,
            "trace_id": trace_id,
            "model_name": "gpt-4.1",
            "provider": "openai",
            "status": "completed",
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
            "cost": 0.45,
            "routing_metadata": {"route_key": "default", "fallback_reason": None},
            "fallback_used": False
        },
    )
    assert model_call.status_code == 200

    tools = await client.get(f"/runs/{run_id}/tool-calls", headers={"Authorization": f"Bearer {tenant_token}"})
    models = await client.get(f"/runs/{run_id}/model-calls", headers={"Authorization": f"Bearer {tenant_token}"})
    spans = await client.get(f"/runs/{run_id}/spans", headers={"Authorization": f"Bearer {tenant_token}"})
    assert tools.status_code == 200 and len(tools.json()) == 1
    assert models.status_code == 200 and models.json()[0]["routing_metadata"]["route_key"] == "default"
    assert spans.status_code == 200 and len(spans.json()) == 1


async def test_mcp_tool_policy_enforcement_and_approval_flow(client, db_session):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token, "Policy", "policy")
    await create_tenant_user(client, admin_token, tenant["id"], "policy@acme.com")
    tenant_login = await client.post("/auth/login", json={"email": "policy@acme.com", "password": "AcmePass123!"})
    token = tenant_login.json()["access_token"]
    app = await client.post(
        "/agent-apps",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Finance Agent", "slug": "finance-agent", "owner": "finops"},
    )
    app_id = app.json()["id"]
    tool = await client.post(
        "/mcp/tools",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "payments.issue_refund",
            "tool_server": "billing-mcp",
            "category": "payments",
            "risk_level": "critical",
            "access_mode": "privileged"
        },
    )
    tool_id = tool.json()["id"]
    policy = await client.post(
        "/mcp/tool-policies",
        headers={"Authorization": f"Bearer {token}"},
        json={"tool_id": tool_id, "agent_app_id": app_id, "decision": "require_approval", "approval_required": True},
    )
    assert policy.status_code == 200
    api_key = await create_api_key(client, admin_token, tenant["id"])

    run_post = await client.post(
        "/ingest/runs",
        headers={"X-API-Key": api_key},
        json={"tenant_id": tenant["id"], "app_id": app_id, "external_run_id": "run-policy", "status": "running"},
    )
    assert run_post.status_code == 200
    runs = await client.get("/runs", headers={"Authorization": f"Bearer {token}"})
    run_id = runs.json()[0]["id"]
    await client.post(
        "/ingest/traces",
        headers={"X-API-Key": api_key},
        json={"run_id": run_id, "tenant_id": tenant["id"], "trace_name": "approval"},
    )
    trace_id = (await client.get(f"/runs/{run_id}/trace", headers={"Authorization": f"Bearer {token}"})).json()[0]["id"]

    ingest = await client.post(
        "/ingest/tool-calls",
        headers={"X-API-Key": api_key},
        json={
            "tenant_id": tenant["id"],
            "app_id": app_id,
            "run_id": run_id,
            "trace_id": trace_id,
            "tool_id": tool_id,
            "tool_name": "payments.issue_refund",
            "tool_server": "billing-mcp",
            "tool_input_summary": "refund order 123"
        },
    )
    assert ingest.status_code == 200

    approvals = await client.get("/approvals", headers={"Authorization": f"Bearer {token}"})
    assert approvals.json()[0]["status"] == "pending"
    approval_id = approvals.json()[0]["id"]
    approve = await client.post(
        f"/approvals/{approval_id}/approve",
        headers={"Authorization": f"Bearer {token}"},
        json={"reason": "finance manager approved"},
    )
    assert approve.status_code == 200

    refreshed = await client.get(f"/runs/{run_id}/tool-calls", headers={"Authorization": f"Bearer {token}"})
    assert refreshed.json()[0]["approval_status"] == "approved"


async def test_model_routing_fallback_metadata(client):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token, "Models", "models")
    await create_tenant_user(client, admin_token, tenant["id"], "models@acme.com")
    token = (await client.post("/auth/login", json={"email": "models@acme.com", "password": "AcmePass123!"})).json()["access_token"]
    endpoint = await client.post(
        "/models/endpoints",
        headers={"Authorization": f"Bearer {token}"},
        json={"provider": "openai", "model_name": "gpt-4.1", "base_url": "https://api.openai.com/v1"},
    )
    endpoint_id = endpoint.json()["id"]
    policy = await client.post(
        "/models/policies",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "prod-default", "allow_fallback": True},
    )
    assert policy.status_code == 200
    rule = await client.post(
        "/models/routing-rules",
        headers={"Authorization": f"Bearer {token}"},
        json={"route_key": "prod-chat", "primary_endpoint_id": endpoint_id, "model_policy_id": policy.json()["id"]},
    )
    assert rule.status_code == 200

    app = await client.post(
        "/agent-apps",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Router Agent", "slug": "router-agent", "owner": "ml-platform"},
    )
    api_key = await create_api_key(client, admin_token, tenant["id"])
    await client.post(
        "/ingest/runs",
        headers={"X-API-Key": api_key},
        json={"tenant_id": tenant["id"], "app_id": app.json()["id"], "external_run_id": "route-run", "status": "completed"},
    )
    run_id = (await client.get("/runs", headers={"Authorization": f"Bearer {token}"})).json()[0]["id"]
    await client.post(
        "/ingest/traces",
        headers={"X-API-Key": api_key},
        json={"run_id": run_id, "tenant_id": tenant["id"], "trace_name": "routing"},
    )
    trace_id = (await client.get(f"/runs/{run_id}/trace", headers={"Authorization": f"Bearer {token}"})).json()[0]["id"]
    await client.post(
        "/ingest/model-calls",
        headers={"X-API-Key": api_key},
        json={
            "tenant_id": tenant["id"],
            "app_id": app.json()["id"],
            "run_id": run_id,
            "trace_id": trace_id,
            "endpoint_id": endpoint_id,
            "policy_id": policy.json()["id"],
            "routing_rule_id": rule.json()["id"],
            "model_name": "gpt-4.1",
            "provider": "openai",
            "status": "completed",
            "prompt_tokens": 10,
            "completion_tokens": 5,
            "total_tokens": 15,
            "cost": 0.02,
            "fallback_used": True,
            "routing_metadata": {"route_key": "prod-chat", "fallback_reason": "capacity"}
        },
    )
    model_calls = await client.get(f"/runs/{run_id}/model-calls", headers={"Authorization": f"Bearer {token}"})
    assert model_calls.json()[0]["fallback_used"] is True
    assert model_calls.json()[0]["routing_metadata"]["fallback_reason"] == "capacity"


async def test_eval_and_bad_case_flow(client, db_session):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token, "Eval", "eval")
    await create_tenant_user(client, admin_token, tenant["id"], "eval@acme.com")
    token = (await client.post("/auth/login", json={"email": "eval@acme.com", "password": "AcmePass123!"})).json()["access_token"]
    app = await client.post(
        "/agent-apps",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Eval Agent", "slug": "eval-agent", "owner": "qa"},
    )
    api_key = await create_api_key(client, admin_token, tenant["id"])
    await client.post(
        "/ingest/runs",
        headers={"X-API-Key": api_key},
        json={"tenant_id": tenant["id"], "app_id": app.json()["id"], "external_run_id": "eval-run", "status": "completed", "total_cost": 1.2},
    )
    run_id = (await client.get("/runs", headers={"Authorization": f"Bearer {token}"})).json()[0]["id"]
    eval_run_response = await client.post(
        "/eval/runs",
        headers={"Authorization": f"Bearer {token}"},
        json={"tenant_id": tenant["id"], "run_id": run_id},
    )
    eval_run_id = eval_run_response.json()["id"]
    result = await process_eval_job(db_session, eval_run_id, run_id)
    await db_session.commit()
    assert result is not None

    result_list = await client.get("/eval/results", headers={"Authorization": f"Bearer {token}"})
    assert result_list.status_code == 200

    bad_case = await client.post(
        "/bad-cases",
        headers={"Authorization": f"Bearer {token}"},
        json={"tenant_id": tenant["id"], "run_id": run_id, "severity": "high", "category": "tool-failure", "description": "Need replay"},
    )
    assert bad_case.status_code == 200


async def test_production_hardening_release_gate_and_headers(client):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token, "Release", "release")
    await create_tenant_user(client, admin_token, tenant["id"], "release@acme.com")
    token = (await client.post("/auth/login", json={"email": "release@acme.com", "password": "AcmePass123!"})).json()["access_token"]
    tool = await client.post(
        "/mcp/tools",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "ops.restart_service", "tool_server": "ops-mcp", "category": "ops", "risk_level": "high", "access_mode": "privileged"},
    )

    previous = release_gate_settings.release_gate_enforced
    release_gate_settings.release_gate_enforced = True
    try:
        blocked = await client.post(
            "/mcp/tool-policies",
            headers={"Authorization": f"Bearer {token}"},
            json={"tool_id": tool.json()["id"], "decision": "deny"},
        )
        assert blocked.status_code == 423
    finally:
        release_gate_settings.release_gate_enforced = previous

    health = await client.get("/health")
    assert health.headers["x-content-type-options"] == "nosniff"


async def test_batch_ingest_to_query_flow(client):
    admin_token = await login(client)
    tenant = await create_tenant(client, admin_token, "Batch", "batch")
    await create_tenant_user(client, admin_token, tenant["id"], "batch@acme.com")
    token = (await client.post("/auth/login", json={"email": "batch@acme.com", "password": "AcmePass123!"})).json()["access_token"]
    app = await client.post(
        "/agent-apps",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Batch Agent", "slug": "batch-agent", "owner": "ops"},
    )
    api_key = await create_api_key(client, admin_token, tenant["id"])

    run_payload = {"tenant_id": tenant["id"], "app_id": app.json()["id"], "external_run_id": "batch-run", "status": "running"}
    await client.post("/ingest/runs", headers={"X-API-Key": api_key}, json=run_payload)
    run_id = (await client.get("/runs", headers={"Authorization": f"Bearer {token}"})).json()[0]["id"]
    batch = await client.post(
        "/ingest/batch",
        headers={"X-API-Key": api_key},
        json={
            "traces": [{"run_id": run_id, "tenant_id": tenant["id"], "trace_name": "batch-trace"}],
            "spans": [],
            "tool_calls": [],
            "model_calls": []
        },
    )
    assert batch.status_code == 200
    traces = await client.get(f"/runs/{run_id}/trace", headers={"Authorization": f"Bearer {token}"})
    assert len(traces.json()) == 1
