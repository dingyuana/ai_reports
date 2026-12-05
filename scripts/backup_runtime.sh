#!/usr/bin/env bash
set -euo pipefail
umask 077

APP_DIR="${APP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
BACKUP_DIR="${BACKUP_DIR:-/data/disk/ai_reports_backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
PYTHON="${PYTHON:-$APP_DIR/.venv/bin/python}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

DB_URL="${DATABASE_URL:-sqlite:///data/users.db}"
DB_PATH="${DB_URL#sqlite:///}"
[[ "$DB_PATH" = /* ]] || DB_PATH="$APP_DIR/$DB_PATH"

if [[ ! -f "$DB_PATH" ]]; then
    echo "数据库不存在: $DB_PATH" >&2
    exit 1
fi
if [[ ! -f "$APP_DIR/.env" ]]; then
    echo ".env 不存在: $APP_DIR/.env" >&2
    exit 1
fi

mkdir -p "$STAGE/data" "$BACKUP_DIR"

"$PYTHON" - "$DB_PATH" "$STAGE/data/users.db" <<'PY'
import sqlite3
import sys

source, target = sys.argv[1], sys.argv[2]
with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
    src.backup(dst)
PY

install -m 600 "$APP_DIR/.env" "$STAGE/.env"

for name in student_reports graded_reports output reports; do
    if [[ -d "$APP_DIR/$name" ]]; then
        cp -a "$APP_DIR/$name" "$STAGE/$name"
    fi
done

for name in criteria.json config.json; do
    if [[ -f "$APP_DIR/$name" ]]; then
        install -m 600 "$APP_DIR/$name" "$STAGE/$name"
    fi
done

ARCHIVE="$BACKUP_DIR/ai_reports_runtime_${TIMESTAMP}.tar.gz"
tar -czf "$ARCHIVE" -C "$STAGE" .

if [[ -n "${BACKUP_PASSPHRASE_FILE:-}" ]]; then
    if ! command -v gpg >/dev/null 2>&1; then
        echo "需要 gpg 才能加密备份" >&2
        exit 1
    fi
    gpg --batch --yes --symmetric --cipher-algo AES256 \
        --passphrase-file "$BACKUP_PASSPHRASE_FILE" \
        -o "${ARCHIVE}.gpg" "$ARCHIVE"
    rm -f "$ARCHIVE"
    ARCHIVE="${ARCHIVE}.gpg"
fi

sha256sum "$ARCHIVE" > "${ARCHIVE}.sha256"

find "$BACKUP_DIR" -maxdepth 1 -type f \
    \( -name 'ai_reports_runtime_*.tar.gz' -o -name 'ai_reports_runtime_*.tar.gz.gpg' -o -name 'ai_reports_runtime_*.sha256' \) \
    -mtime +"$RETENTION_DAYS" -delete

echo "$ARCHIVE"
