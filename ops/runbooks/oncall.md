# On-call Runbook

1. Check `/ops/status`, Prometheus alerts, Grafana dashboards, and Alertmanager silences.
2. If ingestion is failing, confirm PostgreSQL and Redis readiness before touching app pods.
3. Review recent `audit_events`, `tool_calls`, and `approvals` to isolate tenant, app, and policy scope.
4. For risky config changes, require a `config_approval` before enabling or disabling policies in production.
5. Escalate when tool-call failures exceed alert thresholds or approval backlog keeps growing for 15 minutes.

