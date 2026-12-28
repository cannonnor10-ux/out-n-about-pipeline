#!/usr/bin/env bash
# Manual fallback for the weekly Out N About events refresh. GitHub Actions owns the Sunday schedule.
# Source of truth: git repo working copy /workspace/ona-pipeline-repo (origin cannonnor10-ux/out-n-about-pipeline).
# Each run: git pull, copy tracked files into /workspace/ona (runtime dir; code expects that path),
# run, copy refreshed data back into the repo, commit and push.
# Usage: bash /workspace/ona-pipeline-repo/pipeline/run_weekly_local.sh [--no-deploy]
set -uo pipefail
REPO=/workspace/ona-pipeline-repo
ONA=/workspace/ona
LOGDIR=$ONA/pipeline/logs; mkdir -p "$LOGDIR"
LOG=$LOGDIR/weekly-$(date +%Y%m%d).log
NODEPLOY=0; [ "${1:-}" = "--no-deploy" ] && NODEPLOY=1
exec 9>/tmp/ona-weekly.lock; flock -n 9 || { echo "another run is active"; exit 1; }

set -a; . "$ONA/.secrets/env"; set +a
export SUPABASE_SERVICE_KEY="${SUPABASE_SERVICE_KEY:-${SUPABASE_SERVICE_ROLE_KEY:-}}"
export ONA_AUTO_APPROVE=1 TZ=America/Denver
[ -n "${VERCEL_TOKEN:-}" ] || { [ -f "$ONA/.secrets/vercel_token" ] && export VERCEL_TOKEN="$(cat "$ONA/.secrets/vercel_token")"; }

# redact every secret value from the log
redact() { python3 -u -c '
import os,sys
ks=["NPS_API_KEY","RIDB_API_KEY","SUPABASE_ANON_KEY","SUPABASE_SERVICE_KEY","SUPABASE_SERVICE_ROLE_KEY","REVIEW_SECRET","VERCEL_TOKEN","GH_TOKEN","GITHUB_TOKEN"]
v=[os.environ[k] for k in ks if len(os.environ.get(k,""))>=8]
for l in sys.stdin:
    for s in v: l=l.replace(s,"[redacted]")
    sys.stdout.write(l); sys.stdout.flush()'; }
exec > >(redact | tee -a "$LOG") 2>&1
echo "=== weekly run $(date '+%F %T %Z') ==="
PY=$ONA/pipeline/.venv/bin/python
DATA_FILES="pipeline/data/events.json pipeline/data/events_public.json pipeline/data/review_state.json pipeline/data/geocode_cache.json pipeline/data/linkcheck.json pipeline/data/report.md pipeline/data/report.json pipeline/data/locations_report.json pipeline/data/locations_report.md pipeline/data/announcements.json"
visible() { python3 -c "import json;print(sum(not e['hidden_by_default'] for e in json.load(open('$ONA/pipeline/data/events.json'))['events']))"; }
fail() { echo "FAILED: $*"; save_data; exit 1; }
save_data() {
  [ "${SYNCED:-0}" = 1 ] || { echo "not synced, data not saved"; return; }
  cd "$REPO" || return
  for f in $DATA_FILES; do [ -f "$ONA/$f" ] && cp "$ONA/$f" "$f"; done
  git add $DATA_FILES 2>/dev/null
  git -c user.name=ona-events-bot -c user.email=ona-events-bot@users.noreply.github.com commit -qm "events: weekly ingest $(date +%F) (box)" && echo "committed data" || echo "no data changes"
  git push -q && echo "pushed" || echo "push failed"
}

# 1. sync repo -> runtime
cd "$REPO" && git pull -q --rebase || { echo "FAILED: git pull (commit or stash local changes)"; exit 1; }
git ls-files -z | tar --null -cf - -T - | tar -xf - -C "$ONA" || { echo "FAILED: sync"; exit 1; }
SYNCED=1
mkdir -p "$ONA/app/cache/hikeimg" "$ONA/app/cache/shareimg"

# 2. pipeline
cd "$ONA/pipeline"
$PY -m ona_pipeline.review_store pull || fail "review pull"
BEFORE=$(visible); echo "visible events before: $BEFORE"
./run.sh || fail "events pipeline"

# 3. public build (auto-approved content, no demo UI) + empty build
cd "$ONA/app"
export ONA_COUNT_URL="$SUPABASE_URL/rest/v1/rpc/count_click" ONA_COUNT_KEY="$SUPABASE_ANON_KEY"
$PY scripts/make_demo_state.py && $PY scripts/make_demo_hikes.py \
 && $PY build.py --public --site-url https://out-n-about-southern-utah.vercel.app || fail "public build"
echo '{"generated_at":"","count":0,"events":[]}' > /tmp/empty_events.json
echo '{"generated_at":"","attribution":{},"count":0,"hikes":[]}' > /tmp/empty_hikes.json
ONA_COUNT_URL= $PY build.py --events /tmp/empty_events.json --hikes /tmp/empty_hikes.json --out dist-empty --skip-images || fail "empty build"

# 4. verify
fuser -k 8090/tcp 8091/tcp 2>/dev/null
$PY tests/serve.py dist 8090 >/tmp/s90.log 2>&1 & P1=$!
$PY tests/serve.py dist-empty 8091 >/tmp/s91.log 2>&1 & P2=$!
sleep 3
$PY tests/shoot_and_verify.py --base http://localhost:8090 --empty http://localhost:8091 > /tmp/sv.txt 2>&1
kill $P1 $P2 2>/dev/null
grep FAIL /tmp/sv.txt; tail -1 /tmp/sv.txt
tail -1 /tmp/sv.txt | grep -Eq '^([0-9]+)/\1 checks passed' || fail "verification"

# 5. secret scan
for s in "$SUPABASE_SERVICE_KEY" "$NPS_API_KEY" "$RIDB_API_KEY" "${VERCEL_TOKEN:-}" "${REVIEW_SECRET:-}"; do
  [ -z "$s" ] && continue
  grep -rqF -- "$s" dist && fail "secret found in dist"
done; echo "secret scan clean"

# 6. 80% guard
AFTER=$(visible); echo "visible events before $BEFORE after $AFTER"
python3 -c "import sys;sys.exit(0 if $AFTER >= 0.8*$BEFORE else 1)" || fail "event count guard"
python3 - <<PY
import json,collections
ev=json.load(open("$ONA/pipeline/data/events.json"))["events"]
c=collections.Counter(e.get("source") or e.get("source_id") for e in ev if not e["hidden_by_default"])
for k,v in sorted(c.items()): print(f"  {k}: {v}")
PY
grep -iE "greater.zion|santa.clara|page.chamber|carried" "$ONA/pipeline/data/report.md" | head -20

# 7. deploy
if [ $NODEPLOY = 0 ]; then
  [ -n "${VERCEL_TOKEN:-}" ] || fail "no VERCEL_TOKEN"
  ok=0; for i in 1 2 3; do
    $PY -u scripts/deploy_vercel.py > /tmp/deploy.txt 2>&1; tail -3 /tmp/deploy.txt
    grep -q "state READY" /tmp/deploy.txt && { ok=1; break; }
    D=$(grep -o 'dpl_[A-Za-z0-9]*' /tmp/deploy.txt | tail -1)
    if [ -n "$D" ]; then sleep 60; st=$(curl -s -H "Authorization: Bearer $VERCEL_TOKEN" "https://api.vercel.com/v13/deployments/$D" | python3 -c "import json,sys;print(json.load(sys.stdin).get('readyState'))")
      echo "deploy $D state $st"; [ "$st" = READY ] && { ok=1; break; }; fi
    echo "deploy attempt $i failed, retrying"; sleep 30
  done; [ $ok = 1 ] || fail "deploy"
else echo "deploy skipped (--no-deploy)"; fi

# 8. save data back to the repo
save_data
echo "=== done $(date '+%F %T %Z') ==="
