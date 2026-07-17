#!/usr/bin/env bash
set -euo pipefail

: "${REDIS_CONTAINER:=redis}"

docker exec "$REDIS_CONTAINER" redis-cli SAVE
docker cp "$REDIS_CONTAINER:/data/dump.rdb" ./redis-dump.rdb
echo "Redis snapshot saved to ./redis-dump.rdb"

