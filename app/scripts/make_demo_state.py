"""Make the DEMO copy of the review state: real feed events approved for the demo only.

Never touches /workspace/ona/pipeline/data/review_state.json. Copies events.json and
review_state.json into app/demo-data/ and approves, there only, every non-civic event
starting in the next 21 days, keeping at most 3 dates per repeating title (daily
exhibits would otherwise flood the list). Uses the same review code as the CLI.

    /workspace/ona/pipeline/.venv/bin/python scripts/make_demo_state.py
"""
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = "/workspace/ona/pipeline/data"
DEMO = os.path.join(HERE, "demo-data")
DAYS, PER_TITLE = 21, 3

os.makedirs(DEMO, exist_ok=True)
for f in ("events.json", "review_state.json"):
    shutil.copy(os.path.join(REAL, f), os.path.join(DEMO, f))
evs = json.load(open(os.path.join(DEMO, "events.json")))["events"]
lim = (datetime.now(ZoneInfo("America/Denver")) + timedelta(days=DAYS)).date().isoformat()
seen, pick = Counter(), []
for e in evs:
    if e["is_civic"] or e["start"][:10] > lim:
        continue
    seen[e["title"]] += 1
    if seen[e["title"]] <= PER_TITLE:
        pick.append(e["id"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_auto_approve as AUTO  # noqa: E402
if AUTO.ON:
    sys.path.insert(0, "/workspace/ona/pipeline")
    os.environ["ONA_DATA_DIR"] = DEMO
    from ona_pipeline import review as R  # noqa: E402
    st = R.load_state()
    n, held = AUTO.events(st, evs)
    R.save_state(st)
    R._rewrite_status(st)
    print(f"demo AUTO-APPROVE: {n} events auto_demo, {len(held)} held back (see demo-data/auto_approve_report.json); real state untouched")
    sys.exit(0)
env = dict(os.environ, ONA_DATA_DIR=DEMO)
subprocess.run([sys.executable, "-m", "ona_pipeline.review", "approve", *pick, "--note", "DEMO approval for the prototype, not a client decision"],
               cwd="/workspace/ona/pipeline", env=env, check=True, stdout=subprocess.DEVNULL)
print(f"demo: approved {len(pick)} real events in {DEMO} (real state untouched)")
