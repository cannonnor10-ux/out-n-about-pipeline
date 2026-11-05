"""Make a TEST copy of the review state with a few Tuacahn and Greater Zion events approved.

Never touches /workspace/ona/pipeline/data/review_state.json. Copies events.json and
review_state.json into app/sample-data/, then approves a small set there using the
same review code the CLI uses (via ONA_DATA_DIR).

    /workspace/ona/pipeline/.venv/bin/python scripts/make_sample_state.py
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = "/workspace/ona/pipeline/data"
SAMPLE = os.path.join(HERE, "sample-data")
PER_SOURCE = {"tuacahn": 6, "greater-zion": 10}

os.makedirs(SAMPLE, exist_ok=True)
for f in ("events.json", "review_state.json"):
    shutil.copy(os.path.join(REAL, f), os.path.join(SAMPLE, f))
evs = json.load(open(os.path.join(SAMPLE, "events.json")))["events"]
pick = []
for src, n in PER_SOURCE.items():
    seen_titles = set()
    for e in evs:  # events.json is sorted by start, so these are the soonest
        if e["source"] != src or e["is_civic"] or e["title"] in seen_titles:
            continue
        seen_titles.add(e["title"])
        pick.append(e["id"])
        if len(seen_titles) >= n:
            break
env = dict(os.environ, ONA_DATA_DIR=SAMPLE)
py = sys.executable
subprocess.run([py, "-m", "ona_pipeline.review", "approve", *pick, "--note", "sample review state for prototype testing"],
               cwd="/workspace/ona/pipeline", env=env, check=True)
print(f"approved {len(pick)} in {SAMPLE} (real state untouched)")
