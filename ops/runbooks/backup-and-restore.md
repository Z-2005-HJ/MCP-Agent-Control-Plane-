# Backup and Restore

1. Run `ops/backup-postgres.sh` and `ops/backup-redis.sh` before releases.
2. Store the resulting SQL dump and `redis-dump.rdb` in encrypted object storage.
3. For restore, bring the stack to maintenance mode, restore PostgreSQL first, then Redis.
4. Run `alembic upgrade head` after restore if the backup predates the current schema.
5. Finish with `ops/smoke-test.ps1` and verify `/ops/status`, Grafana, and approval queues.

