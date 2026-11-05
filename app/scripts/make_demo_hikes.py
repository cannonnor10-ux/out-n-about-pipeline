"""DEMO copy of the hike review state. Never touches /workspace/ona/pipeline/hikes/data/review_state.json.

Copies hikes.json + review_state.json into app/demo-data/hikes/ and approves there, by id, the best-quality
shown hikes: quality score 75+ with an elevation profile (single clean line, agency data or mapped trailhead).
    /workspace/ona/pipeline/.venv/bin/python scripts/make_demo_hikes.py
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = "/workspace/ona/pipeline/hikes/data"
DEMO = os.path.join(HERE, "demo-data", "hikes")
MIN_SCORE = 75
os.makedirs(DEMO, exist_ok=True)
for f in ("hikes.json", "review_state.json"):
    shutil.copy(os.path.join(REAL, f), os.path.join(DEMO, f))
hk = json.load(open(os.path.join(DEMO, "hikes.json")))["hikes"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_auto_approve as AUTO  # noqa: E402
pick = [h["id"] for h in hk if not h["hidden_by_default"] and h["quality"]["score"] >= MIN_SCORE and h["profile"]]
env = dict(os.environ, ONA_HIKES_DATA_DIR=DEMO)
if AUTO.ON:
    sys.path.insert(0, "/workspace/ona/pipeline")
    from hikes import review as HR  # noqa: E402
    st = HR.load_state(DEMO)
    n, held = AUTO.hikes(st, hk)
    HR.save_state(st, DEMO)
    HR.write_public(DEMO)
    print(f"demo AUTO-APPROVE: {n} hikes auto_demo, {len(held)} held back (real state untouched)")
else:
    subprocess.run([sys.executable, "-m", "hikes.review", "approve", *pick, "--note", "DEMO approval for the prototype, not a client decision"],
                   cwd="/workspace/ona/pipeline", env=env, check=True, stdout=subprocess.DEVNULL)
    print(f"demo: approved {len(pick)} hikes in {DEMO} (real state untouched)")

# nearby camping (RIDB): approve every campground in the demo copy only
rs = "/workspace/ona/pipeline/hikes/data/camping_review_state.json"
if os.path.exists(rs):
    shutil.copy(rs, os.path.join(DEMO, "camping_review_state.json"))
    subprocess.run([sys.executable, "-m", "hikes.camping", "build"], cwd="/workspace/ona/pipeline", env=env, check=True, stdout=subprocess.DEVNULL)
    st = json.load(open(os.path.join(DEMO, "camping_review_state.json")))
    subprocess.run([sys.executable, "-m", "hikes.camping", "approve", *st], cwd="/workspace/ona/pipeline", env=env, check=True, stdout=subprocess.DEVNULL)
    print(f"demo: approved {len(st)} RIDB campgrounds in the demo copy")
