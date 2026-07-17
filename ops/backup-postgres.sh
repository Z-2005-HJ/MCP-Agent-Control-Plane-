#!/usr/bin/env bash
set -euo pipefail

: "${POSTGRES_CONTAINER:=postgres}"
: "${BACKUP_FILE:=postgres-backup.sql}"

docker exec "$POSTGRES_CONTAINER" pg_dump -U controlplane controlplane > "$BACKUP_FILE"
echo "PostgreSQL backup saved to $BACKUP_FILE"

