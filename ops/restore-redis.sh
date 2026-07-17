#!/usr/bin/env bash
set -euo pipefail

: "${REDIS_CONTAINER:=redis}"
: "${DUMP_FILE:=redis-dump.rdb}"

docker cp "$DUMP_FILE" "$REDIS_CONTAINER:/data/dump.rdb"
docker restart "$REDIS_CONTAINER"
echo "Redis snapshot restored from $DUMP_FILE"

