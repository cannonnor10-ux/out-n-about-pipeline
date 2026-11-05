#!/usr/bin/env bash
# Build the demo site and serve it on port 8090 (box only).
set -euo pipefail
cd "$(dirname "$0")"
PY=/workspace/ona/pipeline/.venv/bin/python
$PY scripts/make_demo_state.py            # demo copy of the review state; the real one is never touched
$PY build.py --demo "$@"                  # add --site-url https://... once there is a public URL
pkill -f "http.server 8090" 2>/dev/null || true
exec python3 -m http.server 8090 --bind 0.0.0.0 --directory "$PWD/dist"
