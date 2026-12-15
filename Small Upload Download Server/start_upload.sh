#!/usr/bin/env bash
# Linux / Mac launcher: starts the upload server and the Cloudflare quick tunnel.
cd "$(dirname "$0")" || exit 1

# ---- Set your upload password here ----
export UPLOAD_PASSWORD="change-this-password"

command -v python3 >/dev/null || { echo "python3 not found"; exit 1; }
command -v cloudflared >/dev/null || { echo "cloudflared not found (see guide)"; exit 1; }
python3 -c "import flask" 2>/dev/null || pip3 install flask

python3 upload_server.py &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null' EXIT
sleep 3

echo "Look for the https://....trycloudflare.com link below. Press Ctrl+C to stop."
cloudflared tunnel --url http://localhost:5000
