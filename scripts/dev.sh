#!/usr/bin/env bash
# Runs the whole app on this machine with mock data:
# PocketBase, the API and the web app. Press Ctrl-C to stop everything.
#
#   PB_BIN=/path/to/pocketbase ./scripts/dev.sh
#
# Needs: Python 3.11+, Node 22+, and the PocketBase binary (0.30+),
# downloaded from https://github.com/pocketbase/pocketbase/releases
# Data lives in ./.dev (deleted with: rm -rf .dev).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEV="$ROOT/.dev"
PB_BIN="${PB_BIN:-}"
PB_PORT=8090
API_PORT=8000
WEB_PORT=5173
ADMIN_EMAIL="admin@dev.local"
ADMIN_PASSWORD="dev-admin-pass-123"

die() { echo "error: $*" >&2; exit 1; }

[ -n "$PB_BIN" ] || die "set PB_BIN to the PocketBase binary, e.g. PB_BIN=\$HOME/pocketbase ./scripts/dev.sh"
[ -x "$PB_BIN" ] || die "PB_BIN is not an executable file: $PB_BIN"
command -v python3 >/dev/null || die "python3 not found"
command -v node >/dev/null || die "node not found (needs Node 22+)"
command -v npm >/dev/null || die "npm not found"

mkdir -p "$DEV"
PIDS=()
cleanup() {
  echo; echo "stopping..."
  for pid in "${PIDS[@]:-}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait_for() { # url, name
  for _ in $(seq 1 60); do
    if curl -fs "$1" >/dev/null 2>&1; then return 0; fi
    sleep 1
  done
  die "$2 did not start; see $DEV/*.log"
}

# --- backend environment ---
if [ ! -x "$ROOT/backend/.venv/bin/python" ]; then
  echo "installing backend dependencies..."
  python3 -m venv "$ROOT/backend/.venv"
  "$ROOT/backend/.venv/bin/pip" install -q -e "$ROOT/backend[dev]"
fi

# --- frontend environment ---
if [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "installing frontend dependencies..."
  (cd "$ROOT/frontend" && npm install --no-audit --no-fund)
fi
[ -f "$ROOT/frontend/.env" ] || printf 'PUBLIC_API_URL=http://localhost:%s\nPUBLIC_POCKETBASE_URL=http://localhost:%s\n' "$API_PORT" "$PB_PORT" > "$ROOT/frontend/.env"

# --- PocketBase: schema, superuser, mock content, demo accounts ---
PB_DIR="$DEV/pb"
mkdir -p "$PB_DIR"
if [ ! -f "$DEV/.seeded" ]; then
  echo "creating superuser and schema..."
  "$PB_BIN" superuser upsert "$ADMIN_EMAIL" "$ADMIN_PASSWORD" --dir "$PB_DIR" >/dev/null
fi
"$PB_BIN" serve --http "127.0.0.1:$PB_PORT" --dir "$PB_DIR" \
  --migrationsDir "$ROOT/pocketbase/pb_migrations" >"$DEV/pocketbase.log" 2>&1 &
PIDS+=($!)
wait_for "http://127.0.0.1:$PB_PORT/api/health" "PocketBase"

if [ ! -f "$DEV/.seeded" ]; then
  echo "loading mock content..."
  python3 "$ROOT/scripts/mock_content.py" "$DEV/mock-content.json" >/dev/null
  "$ROOT/backend/.venv/bin/python" "$ROOT/scripts/import_content.py" "$DEV/mock-content.json" \
    --pb "http://127.0.0.1:$PB_PORT" --email "$ADMIN_EMAIL" --password "$ADMIN_PASSWORD" --replace >/dev/null
  echo "creating demo accounts..."
  "$ROOT/backend/.venv/bin/python" "$ROOT/scripts/seed_dev.py" --pb "http://127.0.0.1:$PB_PORT" \
    --email "$ADMIN_EMAIL" --password "$ADMIN_PASSWORD" >/dev/null
  touch "$DEV/.seeded"
fi

# --- API ---
(cd "$ROOT/backend" && \
  POCKETBASE_URL="http://127.0.0.1:$PB_PORT" \
  POCKETBASE_ADMIN_EMAIL="$ADMIN_EMAIL" \
  POCKETBASE_ADMIN_PASSWORD="$ADMIN_PASSWORD" \
  CORS_ORIGINS="[\"http://localhost:$WEB_PORT\",\"http://127.0.0.1:$WEB_PORT\"]" \
  "$ROOT/backend/.venv/bin/uvicorn" app.main:app --port "$API_PORT" >"$DEV/api.log" 2>&1) &
PIDS+=($!)
wait_for "http://127.0.0.1:$API_PORT/api/health" "API"

# --- web ---
(cd "$ROOT/frontend" && npm run dev -- --port "$WEB_PORT" --strictPort >"$DEV/web.log" 2>&1) &
PIDS+=($!)
wait_for "http://127.0.0.1:$WEB_PORT/" "web app"

cat <<MSG

The app is running.

  Web app:       http://localhost:$WEB_PORT
  API docs:      http://127.0.0.1:$API_PORT/docs
  PocketBase:    http://127.0.0.1:$PB_PORT/_/   (superuser: $ADMIN_EMAIL / $ADMIN_PASSWORD)

Demo accounts (password: demo-pass-123):
  admin@demo.local    admin, 5,000,000 toman
  learner@demo.local  member, 2,000,000 toman
  friend@demo.local   member, referral code FRND42

Logs are in $DEV/. Press Ctrl-C to stop.
MSG

wait
