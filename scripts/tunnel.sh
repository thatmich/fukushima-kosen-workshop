#!/usr/bin/env bash
# Serve the workshop on a temporary public HTTPS URL using a Cloudflare quick tunnel.
# Colab cannot reach localhost, and a quick tunnel needs no account, domain, or certificate.
# The URL changes on every run, so the tunnel must start before the server: the site bakes
# PUBLIC_URL into the notebook it hands to students.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

PORT="${PORT:-8000}"
binary="$(command -v cloudflared || echo "$HOME/.local/bin/cloudflared")"
if [[ ! -x "$binary" ]]; then
  echo "cloudflared not found. Install it with:"
  echo "  mkdir -p ~/.local/bin && curl -fsSL -o ~/.local/bin/cloudflared \\"
  echo "    https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \\"
  echo "    && chmod +x ~/.local/bin/cloudflared"
  exit 1
fi

log="$(mktemp)"
"$binary" tunnel --no-autoupdate --url "http://127.0.0.1:$PORT" >"$log" 2>&1 &
tunnel=$!
cleanup() { kill "$tunnel" 2>/dev/null || true; rm -f "$log"; }
trap cleanup EXIT INT TERM

url=""
for _ in $(seq 1 60); do
  kill -0 "$tunnel" 2>/dev/null || break
  url="$(grep -om1 'https://[a-z0-9-]*\.trycloudflare\.com' "$log" || true)"
  [[ -n "$url" ]] && break
  sleep 1
done
if [[ -z "$url" ]]; then
  echo "Could not obtain a tunnel URL. cloudflared reported:"
  cat "$log"
  exit 1
fi

echo
echo "  Students   $url"
echo "  Instructor $url/admin"
echo "  Projector  $url/?view=board"
echo "  Password   private/admin-token.txt"
echo
echo "  This URL is new for this run. Students must download the notebook from it;"
echo "  a notebook from an older URL will fail to submit. Ctrl+C stops both."
echo
PUBLIC_URL="$url" ./run.sh
