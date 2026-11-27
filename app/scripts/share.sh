#!/usr/bin/env bash
# Run Entoli with a free public address for the AI connector (Cloudflare quick tunnel, no account needed).
#
# The tunnel exposes only /mcp and /health. The owner screens and the bank approval stay on
# http://localhost:8000, where Bank of Cyprus sends the browser back. Press Ctrl+C to stop both.
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${PORT:-8000}"
cd "$APP_DIR"

command -v cloudflared >/dev/null || { echo "cloudflared is not installed. See https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/" >&2; exit 1; }
[ -x .venv/bin/python ] || { echo "Missing .venv. From app/: uv venv --python 3.12 && uv pip install -r requirements-dev.txt" >&2; exit 1; }

# Bank settings and credentials live in the repo's .env (never printed).
if [ -z "${ENTOLI_NO_DOTENV:-}" ] && [ -f "$APP_DIR/../.env" ]; then set -a; . "$APP_DIR/../.env"; set +a; fi

LOG="$(mktemp)"
cloudflared tunnel --no-autoupdate --url "http://localhost:$PORT" >"$LOG" 2>&1 &
TUNNEL_PID=$!
trap 'kill "$TUNNEL_PID" 2>/dev/null || true; rm -f "$LOG"' EXIT

URL=""
for _ in $(seq 1 60); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1 || true)"
  [ -n "$URL" ] && break
  kill -0 "$TUNNEL_PID" 2>/dev/null || { echo "The tunnel stopped. Last lines:" >&2; tail -5 "$LOG" >&2; exit 1; }
  sleep 0.5
done
[ -n "$URL" ] || { echo "No public address after 30 seconds." >&2; exit 1; }

export ENTOLI_PUBLIC_URL="$URL"
export ENTOLI_SEED_DEMO="${ENTOLI_SEED_DEMO:-1}"
export ENTOLI_DEMO_LOGIN="${ENTOLI_DEMO_LOGIN:-1}"

echo
echo "  Owner app (this computer only):  http://localhost:$PORT"
echo "  Public address for the connector: $URL"
echo "  In the app open 'AI connections', create a connection, and copy its connector URL."
echo "  The address changes every time you run this script."
echo

.venv/bin/python -m uvicorn gateway.main:create_app --factory --host 127.0.0.1 --port "$PORT" --no-access-log
