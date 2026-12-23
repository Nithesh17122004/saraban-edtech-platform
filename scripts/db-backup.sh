#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
ENV_FILE=${ENV_FILE:-$ROOT_DIR/.env.database}
BACKUP_DIR=${BACKUP_DIR:-$ROOT_DIR/backups/postgres}
RETENTION_DAYS=${RETENTION_DAYS:-14}

if [ ! -f "$ENV_FILE" ]; then
  echo "Missing $ENV_FILE. Copy .env.database.example and configure it first." >&2
  exit 1
fi
set -a
. "$ENV_FILE"
set +a
: "${POSTGRES_DB:?POSTGRES_DB is required}"
: "${POSTGRES_USER:?POSTGRES_USER is required}"
mkdir -p "$BACKUP_DIR"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="$BACKUP_DIR/${POSTGRES_DB}_${STAMP}.dump"

docker compose --env-file "$ENV_FILE" -f "$ROOT_DIR/docker-compose.database.yml" exec -T db \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc > "$OUT"

if [ ! -s "$OUT" ]; then
  rm -f "$OUT"
  echo "Backup failed: output file is empty." >&2
  exit 1
fi
echo "Backup created: $OUT"
find "$BACKUP_DIR" -type f -name '*.dump' -mtime "+$RETENTION_DAYS" -delete
echo "Backups older than $RETENTION_DAYS days removed from this backup folder."