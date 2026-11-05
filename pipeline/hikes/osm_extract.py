"""OpenStreetMap hikes (ODbL, (c) OpenStreetMap contributors).

Overpass is the first choice, but overpass-api.de and its mirrors answered 406/502/504 from this box
(Nov 4, 2026), so the same OSM data is read from Geofabrik daily extracts with pyosmium:
  https://download.geofabrik.de/north-america/us/{utah,arizona,nevada}-latest.osm.pbf
Writes raw/osm.json: route relations (hiking/foot) with member geometry, named path/footway groups
(split by connectivity, 30 m), and highway=trailhead nodes, all inside region.inside().
    python -m hikes.osm_extract [--download]
"""
import json
import math
import os
import subprocess
import sys
import time
from collections import defaultdict

import osmium

from .region import inside

HERE = os.path.dirname(os.path.abspath(__file__))
PBF = os.path.join(HERE, "raw", "pbf")
STATES = ("utah", "arizona", "nevada")
KEEP = ("sac_scale", "surface", "dog", "foot", "trail_visibility", "operator", "access", "website", "wikidata",
        "description", "distance", "roundtrip", "highway", "seasonal", "informal")


def hav(a, b):
    R = 6371008.8
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def length(pts):
    return sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


class Rel(osmium.SimpleHandler):
    def __init__(s):
        super().__init__()
        s.rels, s.wanted = {}, set()

    def relation(s, r):
        t = r.tags
        if t.get("route") in ("hiking", "foot") and t.get("name"):
            ways = [m.ref for m in r.members if m.type == "w"]
            s.rels[r.id] = {"name": t.get("name"), "tags": dict(t), "ways": ways}
            s.wanted.update(ways)


class Ways(osmium.SimpleHandler):
    def __init__(s, wanted):
        super().__init__()
        s.wanted, s.geom, s.paths, s.trailheads = wanted, {}, [], []

    def node(s, n):
        if n.tags.get("highway") == "trailhead" and n.location.valid() and inside(n.location.lat, n.location.lon):
            s.trailheads.append({"id": n.id, "name": n.tags.get("name"), "lat": n.location.lat, "lon": n.location.lon,
                                 "tags": {k: v for k, v in n.tags if k in ("name", "operator", "fee", "description", "website", "access", "parking")}})

    def way(s, w):
        hw = w.tags.get("highway")
        named = hw in ("path", "footway", "track") and w.tags.get("name") and w.tags.get("access") not in ("private", "no") \
            and (hw != "track" or w.tags.get("foot") == "designated")
        if w.id not in s.wanted and not named:
            return
        try:
            pts = [(round(n.lat, 6), round(n.lon, 6)) for n in w.nodes]
        except osmium.InvalidLocationError:
            return
        if not pts or not any(inside(*p) for p in pts):
            return
        if w.id in s.wanted:
            s.geom[w.id] = pts
        if named:
            s.paths.append({"id": w.id, "name": w.tags.get("name"), "pts": pts, "tags": {k: w.tags.get(k) for k in KEEP if w.tags.get(k)}})


def extract(state):
    f = os.path.join(PBF, f"{state}.osm.pbf")
    r = Rel()
    r.apply_file(f)
    w = Ways(r.wanted)
    w.apply_file(f, locations=True, idx="flex_mem")
    routes = []
    for rid, rel in r.rels.items():
        segs = [w.geom[x] for x in rel["ways"] if x in w.geom]
        if not segs:
            continue
        routes.append({"osm": f"relation/{rid}", "name": rel["name"], "tags": rel["tags"], "segments": segs,
                       "complete": len(segs) == len(rel["ways"]), "state": state})
    groups = defaultdict(list)
    for p in w.paths:
        groups[p["name"].strip().lower()].append(p)
    named = []
    for ps in groups.values():
        comps = []
        for p in ps:
            hit = [c for c in comps if any(hav(p["pts"][e], q["pts"][g]) < 30 for q in c for e in (0, -1) for g in (0, -1))]
            comps = [c for c in comps if c not in hit] + [[p] + [x for c in hit for x in c]]
        for c in comps:
            named.append({"osm": "way/" + str(c[0]["id"]), "ways": [p["id"] for p in c], "name": c[0]["name"], "state": state,
                          "tags": {k: v for p in c for k, v in p["tags"].items()}, "segments": [p["pts"] for p in c]})
    return routes, named, w.trailheads


def main():
    if "--download" in sys.argv:
        for s in STATES:
            subprocess.run(["curl", "-sSL", "-m", "900", "-o", os.path.join(PBF, f"{s}.osm.pbf"),
                            f"https://download.geofabrik.de/north-america/us/{s}-latest.osm.pbf"], check=True)
    R, P, T = [], [], []
    for s in STATES:
        a, b, c = extract(s)
        R += a; P += b; T += c
        print(s, len(a), len(b), len(c), file=sys.stderr)
    seen = set()
    T = [t for t in T if not (t["id"] in seen or seen.add(t["id"]))]
    json.dump({"source": "OpenStreetMap via Geofabrik extracts", "license": "ODbL 1.0, (c) OpenStreetMap contributors",
               "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "routes": R, "named_paths": P, "trailheads": T},
              open(os.path.join(HERE, "raw", "osm.json"), "w"))
    print("osm", len(R), len(P), len(T))


if __name__ == "__main__":
    main()
