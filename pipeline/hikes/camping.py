"""Nearby camping from recreation.gov RIDB (public domain US Gov data; key from $RIDB_API_KEY, never written out).

    python -m hikes.camping fetch     -> raw/ridb.json (campground facilities in the region, campsite counts near hikes)
    python -m hikes.camping build     -> data/camping.json (+ camping_review_state.json, new ids pending)
    python -m hikes.camping approve ID [ID ...] | reject ID ... | stats
Skips cleanly when RIDB_API_KEY is not set. Polite: 1.3 s between calls (RIDB allows 50/min).
ONA_HIKES_DATA_DIR points at a copy (the demo).
"""
import json
import math
import os
import re
import sys
import time

import requests

from .region import inside
from .review import data_dir

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "ridb.json")
API = "https://ridb.recreation.gov/api/v1"
RADIUS_MI = 10
ATTR = {"name": "Recreation.gov (RIDB)", "license": "Public domain (US Government data)", "home": "https://ridb.recreation.gov/"}


def hav_mi(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def _get(path, key, **params):
    for i in range(4):
        try:
            r = requests.get(API + path, params=params, headers={"apikey": key, "User-Agent": "OutNAboutHikes/1.0"}, timeout=90)
            time.sleep(1.3)
            if r.status_code == 429:
                time.sleep(30)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print("retry", path, type(e).__name__, file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise SystemExit("RIDB failed: " + path)


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def fetch():
    key = os.environ.get("RIDB_API_KEY")
    if not key:
        print("RIDB_API_KEY not set, skipping recreation.gov", file=sys.stderr)
        return None
    out = {}
    for st in ("UT", "AZ", "NV"):
        off = 0
        while True:
            d = _get("/facilities", key, state=st, activity="CAMPING", limit=50, offset=off, full="true")
            rec = d.get("RECDATA", [])
            for f in rec:
                try:
                    la, lo = float(f["FacilityLatitude"]), float(f["FacilityLongitude"])
                except (TypeError, ValueError):
                    continue
                if not la or not inside(la, lo) or f.get("Enabled") is False:
                    continue
                if "camp" not in (f.get("FacilityTypeDescription") or "").lower() and "camp" not in (f.get("FacilityName") or "").lower():
                    continue
                org = (f.get("ORGANIZATION") or [{}])[0].get("OrgAbbrevName")
                fid = str(f["FacilityID"])
                res = str(f.get("Reservable")).lower() == "true"
                out[fid] = {"id": "ridb:" + fid, "ridb_id": fid, "name": f["FacilityName"].strip(), "type": f.get("FacilityTypeDescription"),
                            "lat": la, "lon": lo, "org": org, "reservable": res,
                            "url": f"https://www.recreation.gov/camping/campgrounds/{fid}",
                            "reservation_url": f.get("FacilityReservationURL") or None,
                            "fee": clean(f.get("FacilityUseFeeDescription"))[:240] or None,
                            "directions": clean(f.get("FacilityDirections"))[:300] or None,
                            "phone": (f.get("FacilityPhone") or "").strip() or None, "updated": f.get("LastUpdatedDate")}
            off += len(rec)
            if not rec or off >= d["METADATA"]["RESULTS"]["TOTAL_COUNT"]:
                break
        print(st, len(out), file=sys.stderr)
    # campsite counts only for campgrounds near a hike candidate
    hikes = json.load(open(os.path.join(HERE, "data", "hikes.json")))["hikes"]
    ths = [(h["trailhead"]["lat"], h["trailhead"]["lon"]) for h in hikes if not h["hidden_by_default"] and h["trailhead"]["lat"]]
    near = [c for c in out.values() if any(abs(c["lat"] - a) < 0.2 and hav_mi((c["lat"], c["lon"]), (a, b)) <= RADIUS_MI for a, b in ths)]
    for i, c in enumerate(near):
        d = _get(f"/facilities/{c['ridb_id']}/campsites", key, limit=1)
        c["campsites"] = d["METADATA"]["RESULTS"]["TOTAL_COUNT"]
        if i % 50 == 0:
            print("campsites", i, len(near), file=sys.stderr)
    json.dump({"source": ATTR, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "facilities": list(out.values())}, open(RAW, "w"), indent=0)
    print("ridb campgrounds in region", len(out), "near hikes", len(near))
    return len(out)


def _state_f(d):
    return os.path.join(d, "camping_review_state.json")


def load_state(d=None):
    f = _state_f(d or data_dir())
    return json.load(open(f)) if os.path.exists(f) else {}


def save_state(st, d=None):
    d = d or data_dir()
    tmp = _state_f(d) + ".tmp"
    json.dump(st, open(tmp, "w"), indent=1, sort_keys=True)
    os.replace(tmp, _state_f(d))


def build(d=None):
    d = d or data_dir()
    if not os.path.exists(RAW):
        print("no raw/ridb.json, run fetch first (needs RIDB_API_KEY)", file=sys.stderr)
        return
    fac = json.load(open(RAW))["facilities"]
    st = load_state(d)
    new = 0
    for c in fac:
        if c["id"] not in st:
            st[c["id"]] = {"status": "pending", "name": c["name"], "first_seen": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
            new += 1
        c["review_status"] = st[c["id"]]["status"]
    save_state(st, d)
    hikes = json.load(open(os.path.join(d, "hikes.json")))["hikes"]
    near = {}
    for h in hikes:
        th = (h["trailhead"]["lat"], h["trailhead"]["lon"])
        if not th[0]:
            continue
        cs = sorted(((round(hav_mi(th, (c["lat"], c["lon"])), 1), c["id"]) for c in fac if abs(c["lat"] - th[0]) < 0.2), key=lambda x: x[0])
        cs = [x for x in cs if x[0] <= RADIUS_MI][:5]
        if cs:
            near[h["id"]] = [{"id": i, "mi": m} for m, i in cs]
    doc = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "attribution": ATTR, "radius_mi": RADIUS_MI,
           "facilities": {c["id"]: c for c in fac}, "near_hikes": near}
    json.dump(doc, open(os.path.join(d, "camping.json"), "w"))
    print(json.dumps({"campgrounds": len(fac), "new_pending": new, "approved": sum(c["review_status"] == "approved" for c in fac),
                      "hikes_with_camping_within_10mi": len(near)}))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "fetch":
        fetch()
    elif cmd == "build":
        build()
    elif cmd in ("approve", "reject", "reset"):
        st = load_state()
        for i in sys.argv[2:]:
            if i in st:
                st[i].update(status={"approve": "approved", "reject": "rejected", "reset": "pending"}[cmd], reviewed_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        save_state(st)
        build()
    else:
        from collections import Counter
        print(dict(Counter(v["status"] for v in load_state().values())))


if __name__ == "__main__":
    main()
