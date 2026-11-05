#!/usr/bin/env bash
# Run the Out N About events pipeline once. Safe to run on a schedule.
# Usage: ./run.sh [--only greater-zion,tuacahn] [--no-linkcheck] [--fresh-links]
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
# single-run lock so overlapping cron runs do not collide
exec 9>data/.run.lock
flock -n 9 || { echo "another run is in progress"; exit 0; }
.venv/bin/python -m ona_pipeline.run "$@"
