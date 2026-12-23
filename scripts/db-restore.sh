#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
ENV_FILE=${ENV_FILE:-$ROOT_DIR/.env.database}
BACKUP_FILE=${1:-}

if [ -z "$BACKUP_FILE" ] || [ ! -s "$BACKUP_FILE" ]; then
  echo "Usage: CONFIRM_RESTORE=YES $0 /absolute/path/to/backup.dump" >&2
  exit 2
fi
if [ "${CONFIRM_RESTORE:-}" != "YES" ]; then
  echo "Restore overwrites objects in the target database. Set CONFIRM_RESTORE=YES to proceed." >&2
  exit 2
fi
if [ ! -f "$ENV_FILE" ]; then
  echo "Missing $ENV_FILE." >&2
  exit 1
fi
set -a
. "$ENV_FILE"
set +a
: "${POSTGRES_DB:?POSTGRES_DB is required}"
: "${POSTGRES_USER:?POSTGRES_USER is required}"

docker compose --env-file "$ENV_FILE" -f "$ROOT_DIR/docker-compose.database.yml" exec -T db \
  pg_restore --clean --if-exists --no-owner --exit-on-error -U "$POSTGRES_USER" -d "$POSTGRES_DB" < "$BACKUP_FILE"
echo "Restore completed from: $BACKUP_FILE"