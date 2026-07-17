#!/usr/bin/env bash
set -euo pipefail

: "${POSTGRES_CONTAINER:=postgres}"
: "${BACKUP_FILE:=postgres-backup.sql}"

cat "$BACKUP_FILE" | docker exec -i "$POSTGRES_CONTAINER" psql -U controlplane -d controlplane
echo "PostgreSQL restore completed from $BACKUP_FILE"

