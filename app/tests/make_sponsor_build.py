"""Build a throwaway site with TEST sponsor records into dist-sponsored/ (never deployed).
Approves allowed records through the real review code, then sneaks a banned and an expired record into the
public file to prove the build re-checks and drops them. Counter points at a mock URL the test intercepts.

    /workspace/ona/pipeline/.venv/bin/python tests/make_sponsor_build.py && python3 tests/serve.py dist-sponsored 8092
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/workspace/ona/pipeline")
d = tempfile.mkdtemp(prefix="ona-spon-")
os.environ["ONA_SPONSORS_DIR"] = d
from ona_pipeline import sponsors as S  # noqa: E402

dist = os.path.join(HERE, "dist")
html = open(os.path.join(dist, "events.html")).read()
ev = re.search(r'data-id="([^"]+)"', html).group(1)
hike = None
for root, _, files in os.walk(os.path.join(dist, "h")):
    if "index.html" in files and "Nearby camping" in open(os.path.join(root, "index.html")).read():
        hike = "/" + os.path.relpath(root, dist) + "/"; break
t = date.today()
iso = lambda x: x.isoformat()  # noqa: E731
recs = [
    {"id": "test-cafe", "name": "Test Cafe (sample)", "kind": "sponsored", "category": "restaurant", "description": "Breakfast and lunch, beer and wine with dinner.",
     "link": "https://example.com/cafe", "start": iso(t - timedelta(days=1)), "end": iso(t + timedelta(days=30)), "placements": ["presented_by:home", "presented_by:events", "presented_by:hikes"]},
    {"id": "test-pin", "name": "Test Promoter (sample)", "kind": "featured", "category": "events", "link": "https://example.com/pin",
     "start": iso(t), "end": iso(t + timedelta(days=7)), "placements": [f"event_pin:{ev}"]},
    {"id": "test-gear", "name": "Test Gear Shop (sample)", "kind": "affiliate", "category": "outfitter", "description": "Water filters and day packs.",
     "link": "https://example.com/gear", "start": iso(t), "end": iso(t + timedelta(days=60)), "placements": ["plan_trip"]},
]
bad = [
    {"id": "test-taproom", "name": "Test Taproom", "kind": "sponsored", "category": "brewery", "link": "https://example.com/tap",
     "start": iso(t), "end": iso(t + timedelta(days=9)), "placements": ["presented_by:home"]},
    {"id": "test-expired", "name": "Expired Outfitter", "kind": "sponsored", "category": "outfitter", "link": "https://example.com/old",
     "start": iso(t - timedelta(days=40)), "end": iso(t - timedelta(days=10)), "placements": ["presented_by:home", "plan_trip"]},
]
json.dump({"records": recs + bad}, open(os.path.join(d, "sponsors.json"), "w"))
for r in recs + [bad[1]]:
    S.set_status([r["id"]], "approved", note="test fixture")
try:
    S.set_status(["test-taproom"], "approved")
    sys.exit("banned record was approved")
except ValueError as e:
    print("refused as expected:", str(e)[:80])
pub = json.load(open(os.path.join(d, "sponsors_public.json")))
assert [r["id"] for r in pub["records"]] == ["test-cafe", "test-pin", "test-gear", "test-expired"], pub
pub["records"].append(bad[0])  # simulate a hand-edited file; the build must still drop it
json.dump(pub, open(os.path.join(d, "sponsors_public.json"), "w"))
json.dump(hike, open(os.path.join(HERE, "tests", "sponsor_fixture", "hike_path.txt"), "w"))
env = dict(os.environ, ONA_COUNT_URL="http://localhost:8092/mock-count/rest/v1/rpc/count_click", ONA_COUNT_KEY="test-anon-key")
subprocess.run([sys.executable, "build.py", "--demo", "--skip-nws", "--out", os.path.join(HERE, "dist-sponsored"),
                "--sponsors", os.path.join(d, "sponsors_public.json")], cwd=HERE, env=env, check=True)
print("event pin:", ev, "hike:", hike)
