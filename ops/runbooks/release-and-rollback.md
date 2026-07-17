# Release and Rollback

1. Apply `ops/preflight.ps1` in the target environment.
2. Request a config approval via `ops/request-release-approval.ps1`.
3. Deploy images, then run `alembic upgrade head`.
4. Execute `ops/smoke-test.ps1`.
5. If rollback is needed, redeploy the previous image set, restore PostgreSQL/Redis backups if schema or data changed, and re-run smoke tests.

