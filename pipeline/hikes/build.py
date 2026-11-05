"""Merge OSM + NPS + USFS + UGRC (+ NPS API, official figures, legacy data.json) into one record per hike.

    python -m hikes.build            -> hikes/data/hikes.json, hikes_public.json, review_state.json (new ids pending)
Rules: official figures win; computed numbers are "estimated"; broken/partial routes are hidden by default;
the 89 legacy trails are kept, marked unverified, matched to a real source where possible. Nothing invented.
"""
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict

from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge
from shapely.strtree import STRtree

from . import elevation
from .region import inside

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
DATA = os.environ.get("ONA_HIKES_DATA_DIR") or os.path.join(HERE, "data")
sys.path.insert(0, "/workspace/ona/app")
from lib.timeofday import TOWN_LL  # noqa: E402
sys.path.insert(0, "/workspace/ona/pipeline")
from ona_pipeline import geo  # noqa: E402

M_LAT, M_LON = 110540.0, 111320.0 * math.cos(math.radians(37.5))
SRC = {
    "osm": {"name": "OpenStreetMap", "license": "ODbL 1.0, (c) OpenStreetMap contributors", "home": "https://www.openstreetmap.org/copyright"},
    "nps": {"name": "National Park Service trails", "license": "Public domain", "home": "https://public-nps.opendata.arcgis.com/"},
    "usfs": {"name": "USDA Forest Service trails", "license": "Public domain", "home": "https://data.fs.usda.gov/geodata/edw/datasets.php"},
    "ugrc": {"name": "Utah UGRC Trails and Pathways", "license": "Utah SGID open data", "home": "https://gis.utah.gov/products/sgid/transportation/trails-and-pathways/"},
    "nps_api": {"name": "NPS API (Things To Do)", "license": "Public domain", "home": "https://www.nps.gov/subjects/developer/index.htm"},
    "usgs": {"name": "USGS 3DEP 10 m elevation", "license": "Public domain", "home": "https://www.usgs.gov/3d-elevation-program"},
    "legacy": {"name": "Earlier Out N About trail list (unverified)", "license": "Internal", "home": None},
}
STOP = {"trail", "trl", "tr", "the", "path", "route", "hiking", "foot", "footpath", "hike", "nt", "national", "recreation"}
NOT_HIKE = re.compile(r"\b(sidewalk|crosswalk|connector|bike lane|bikeway|parking|street|avenue|ave|blvd|boulevard|highway|hwy|canal|ditch|"
                      r"road|rd|jeep|ohv|atv|utv|access road|frontage|underpass|tunnel|bridge path|golf|cart path|bmx|pump track|skills)\b", re.I)
PRIO = {"osm_rel": 0, "nps": 1, "usfs": 2, "osm_path": 3, "ugrc": 4}


def xy(lat, lon):
    return (lon * M_LON, lat * M_LAT)


def ll(x, y):
    return (y / M_LAT, x / M_LON)


def norm(name):
    s = (name or "").lower().replace("&", " and ").replace("'", "")
    s = re.sub(r"#?\d+[a-z]?\b", " ", s) if re.search(r"[a-z]{3}", s) else s
    toks = [t for t in re.split(r"[^a-z0-9]+", s) if t and t not in STOP]
    return " ".join(toks)


def hav(a, b):
    R = 6371008.8
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def group_conn(items, key):
    """items with 'segs'; group by key and endpoint connectivity (30 m)."""
    by = defaultdict(list)
    for it in items:
        by[key(it)].append(it)
    out = []
    for k, ps in by.items():
        comps = []
        for p in ps:
            ends = [s[e] for s in p["segs"] for e in (0, -1)]
            hit = [c for c in comps if any(hav(a, b) < 30 for q in c for s in q["segs"] for b in (s[0], s[-1]) for a in ends)]
            comps = [c for c in comps if c not in hit] + [[p] + [x for c in hit for x in c]]
        out += comps
    return out


# ------------------------------------------------------------------ candidates
def load_candidates():
    C = []
    osm = json.load(open(os.path.join(RAW, "osm.json")))
    for r in osm["routes"]:
        C.append({"src": "osm_rel", "sid": "osm:" + r["osm"], "name": r["name"], "segs": r["segments"], "tags": r["tags"], "complete": r["complete"],
                  "url": "https://www.openstreetmap.org/" + r["osm"]})
    for p in osm["named_paths"]:
        C.append({"src": "osm_path", "sid": "osm:" + p["osm"], "name": p["name"], "segs": p["segments"], "tags": p["tags"], "complete": True,
                  "url": "https://www.openstreetmap.org/" + p["osm"], "ways": p["ways"]})
    for layer, kf, nf in (("nps", lambda a: (a["TRLNAME"], a["UNITCODE"]), "TRLNAME"),
                          ("usfs", lambda a: a["trail_cn"] or a["trail_name"], "trail_name"),
                          ("ugrc", lambda a: (a["PrimaryName"], a["County"]), "PrimaryName")):
        d = json.load(open(os.path.join(RAW, f"{layer}.json")))
        items = [{"attrs": f["attrs"], "segs": f["paths"]} for f in d["features"]]
        for comp in group_conn(items, lambda it: kf(it["attrs"])):
            a0 = comp[0]["attrs"]
            ids = sorted(str(c["attrs"].get("OBJECTID") or c["attrs"].get("objectid")) for c in comp)
            C.append({"src": layer, "sid": f"{layer}:{kf(a0)}:{ids[0]}", "name": a0[nf], "segs": [s for c in comp for s in c["segs"]],
                      "attrs_list": [c["attrs"] for c in comp], "complete": True, "url": d["url"] + f"/query?where=OBJECTID={ids[0]}&outFields=*&f=html".replace("OBJECTID", "objectid" if layer == "usfs" else "OBJECTID")})
    return C, osm["trailheads"]


def chain(segs):
    """-> (list of (lat, lon) ordered, parts_before_join, max_gap_m, total_len_m)"""
    lines = [LineString([xy(*p) for p in s]) for s in segs if len(s) > 1]
    if not lines:
        return None, 0, 0, 0
    m = linemerge(MultiLineString(lines))
    parts = [m] if m.geom_type == "LineString" else list(m.geoms)
    total = sum(p.length for p in parts)
    n0 = len(parts)
    parts.sort(key=lambda g: -g.length)
    seq = list(parts[0].coords)
    rest = parts[1:]
    gap_max = 0.0
    while rest:
        best = None
        for i, g in enumerate(rest):
            c = list(g.coords)
            for rev in (False, True):
                cc = c[::-1] if rev else c
                for at_end in (True, False):
                    a = seq[-1] if at_end else seq[0]
                    b = cc[0] if at_end else cc[-1]
                    d = math.dist(a, b)
                    if best is None or d < best[0]:
                        best = (d, i, cc, at_end)
        d, i, cc, at_end = best
        gap_max = max(gap_max, d)
        seq = seq + cc if at_end else cc + seq
        rest.pop(i)
    return [ll(*p) for p in seq], n0, gap_max, total


def resample(pts, n):
    d = [0.0]
    for i in range(1, len(pts)):
        d.append(d[-1] + hav(pts[i - 1], pts[i]))
    L = d[-1]
    out, j = [], 0
    for k in range(n):
        t = L * k / (n - 1)
        while j < len(d) - 2 and d[j + 1] < t:
            j += 1
        f = 0 if d[j + 1] == d[j] else (t - d[j]) / (d[j + 1] - d[j])
        out.append((pts[j][0] + f * (pts[j + 1][0] - pts[j][0]), pts[j][1] + f * (pts[j + 1][1] - pts[j][1])))
    return out, L


def simplify(pts, tol_m):
    g = LineString([xy(*p) for p in pts]).simplify(tol_m)
    return [[round(a, 5), round(b, 5)] for a, b in (ll(*c) for c in g.coords)]


def tokset(s):
    return set(norm(s).split())


def sim(a, b):
    A, B = tokset(a), tokset(b)
    if not A or not B:
        return 0
    if A <= B or B <= A:
        return 0.9 if min(len(A), len(B)) >= 1 else 0
    return len(A & B) / len(A | B)


def fs(key, status, url=None, note=None):
    s = dict(SRC[key])
    s.update(status=status)
    if url:
        s["url"] = url
    if note:
        s["note"] = note
    return s


def nearest_town(lat, lon):
    best = min(TOWN_LL.items(), key=lambda kv: hav((lat, lon), kv[1]))
    return best[0], hav((lat, lon), best[1]) / 1609.34


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    C, TH = load_candidates()
    def _mostly_inside(c):  # at least half the mapped points inside the region (routes that only dip in are dropped)
        pts = [p for s in c["segs"] for p in s]
        return pts and sum(inside(*p) for p in pts) * 2 >= len(pts)
    C = [c for c in C if c["name"] and _mostly_inside(c)]
    print("candidates", Counter(c["src"] for c in C), file=sys.stderr)
    for c in C:
        c["line"] = MultiLineString([LineString([xy(*p) for p in s]) for s in c["segs"] if len(s) > 1])
        c["n"] = norm(c["name"])
    # cluster: same normalized name and within 250 m
    by = defaultdict(list)
    for i, c in enumerate(C):
        if c["n"]:
            by[c["n"]].append(i)
    parent = list(range(len(C)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for ids in by.values():
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                i, j = ids[a], ids[b]
                if find(i) != find(j) and C[i]["line"].distance(C[j]["line"]) < 250:
                    parent[find(i)] = find(j)
    clusters = defaultdict(list)
    for i in range(len(C)):
        if C[i]["n"]:
            clusters[find(i)].append(C[i])
    th_pts = [Point(*xy(t["lat"], t["lon"])) for t in TH]
    th_tree = STRtree(th_pts)
    nps_api = json.load(open(os.path.join(RAW, "nps_api.json")))["items"] if os.path.exists(os.path.join(RAW, "nps_api.json")) else []
    official = json.load(open(os.path.join(HERE, "official.json")))["items"]

    hikes = []
    for cl in clusters.values():
        cl = combine_same_source(cl)
        cl.sort(key=lambda c: (PRIO[c["src"]] + (5 if c["src"] == "osm_rel" and not c["complete"] else 0), -c["line"].length))
        best, alt = None, []
        for c in cl:
            pts, n0, gap, tot = chain(c["segs"])
            if pts is None:
                continue
            alt.append((c, pts, n0, gap, tot))
        if not alt:
            continue
        ok = [a for a in alt if a[3] <= 60 and a[0]["complete"]]
        c, pts, n0, gap, tot = (ok or alt)[0]
        hikes.append({"cluster": cl, "prim": c, "pts": pts, "parts": n0, "gap": gap, "total_m": tot})
    print("clusters", len(hikes), round(time.time() - t0), "s", file=sys.stderr)

    out = []
    for h in hikes:
        c, pts = h["prim"], h["pts"]
        cl = h["cluster"]
        srcs = sorted({x["src"].split("_")[0] for x in cl})
        L = sum(hav(pts[i - 1], pts[i]) for i in range(1, len(pts)))
        loop = hav(pts[0], pts[-1]) < 150 and L > 400
        hidden = []
        if h["gap"] > 60:
            hidden.append(f"broken route: {h['parts']} pieces, largest gap {h['gap']:.0f} m")
        if not c["complete"]:
            hidden.append("partial: OSM relation is missing member ways in the extract")
        if L < 400:
            hidden.append("too short (under 0.25 mi)")
        if L > 48000:
            hidden.append("long-distance route section (over 30 mi), not a day hike")
        if NOT_HIKE.search(c["name"]):
            hidden.append("name looks like a road, connector or urban path")
        if h["total_m"] > 1.6 * L + 200 and h["gap"] <= 60:
            hidden.append("branched network, no single route line")
        # trailhead
        th, th_src = None, None
        ends = [pts[0]] if loop else [pts[0], pts[-1]]
        for ei, e in enumerate(ends):
            for k in th_tree.query(Point(*xy(*e)).buffer(400)):
                t = TH[int(k)]
                d = hav(e, (t["lat"], t["lon"]))
                if th is None or d < th[1]:
                    th = (t, d, ei)
        if th and th[2] == 1:
            pts = pts[::-1]
        if th:
            trailhead = {"lat": th[0]["lat"], "lon": th[0]["lon"], "name": th[0].get("name"), "src": fs("osm", "sourced", f'https://www.openstreetmap.org/node/{th[0]["id"]}')}
        else:
            trailhead = None
        # NPS API thing-to-do near the start with a similar name
        napi = None
        for x in nps_api:
            if sim(x["title"], c["name"]) >= 0.5 and hav((x["lat"], x["lon"]), pts[0]) < 3000:
                napi = x
                break
        if not trailhead and napi and hav((napi["lat"], napi["lon"]), pts[0]) < 500:
            trailhead = {"lat": napi["lat"], "lon": napi["lon"], "name": napi.get("location"), "src": fs("nps_api", "verified", napi["url"])}
        out.append({"h": h, "c": c, "pts": pts, "L": L, "loop": loop, "hidden": hidden, "trailhead": trailhead, "napi": napi, "srcs": srcs})
    print("records", len(out), round(time.time() - t0), "s", file=sys.stderr)

    # elevation only for candidates that can be shown
    todo = [r for r in out if not r["hidden"]]
    print("elevation for", len(todo), file=sys.stderr)
    for i, r in enumerate(todo):
        n = max(30, min(200, int(r["L"] / 40)))
        rs, _ = resample(r["pts"], n)
        el = elevation.sample(rs)
        if sum(e is None for e in el) > n * 0.2:
            r["hidden"].append("no elevation data")
            continue
        last = next(e for e in el if e is not None)
        prof = []
        for k, e in enumerate(el):
            e = last if e is None else e
            last = e
            prof.append([round(r["L"] / 1609.34 * k / (n - 1), 3), round(e * 3.28084)])
        r["profile"] = prof
        if not r["trailhead"]:  # start at the lower end when no mapped trailhead (most desert hikes climb from the car)
            if not r["loop"] and prof[-1][1] < prof[0][1]:
                r["pts"] = r["pts"][::-1]
                r["profile"] = [[round(prof[-1][0] - d, 3), e] for d, e in prof[::-1]]
        if i % 300 == 0:
            elevation.save()
            print("  elev", i, round(time.time() - t0), "s", file=sys.stderr)
    elevation.save()

    recs = [finish(r, official) for r in out]
    recs = [r for r in recs if r]
    dedupe(recs)
    apply_official(recs, official)
    recs = attach_legacy(recs)
    sanity(recs)
    # stable unique slugs
    seen = Counter()
    for r in sorted(recs, key=lambda r: (-r["quality"]["score"], r["id"])):
        base = r["slug"]
        seen[base] += 1
        if seen[base] > 1:
            r["slug"] = f'{base}-{r["id"][3:8]}'
    write(recs)


def finish(r, official):
    c, pts, L = r["c"], r["pts"], r["L"]
    cl = r["h"]["cluster"]
    srcs = r["srcs"]
    name = c["name"].strip()
    if c["src"] in ("ugrc", "usfs") and name.isupper():
        name = name.title()
    hid = "hk-" + hashlib.sha1(c["sid"].encode()).hexdigest()[:10]
    start = r["trailhead"] or {"lat": pts[0][0], "lon": pts[0][1], "name": None, "src": fs("osm" if c["src"].startswith("osm") else c["src"].split("_")[0], "estimated",
                                                                                         note="start of the mapped route line; no mapped trailhead within 400 m")}
    town, town_mi = nearest_town(start["lat"], start["lon"])
    one_way_mi = L / 1609.34
    fields = {}
    # distance
    dist = {"value": round(one_way_mi if r["loop"] else 2 * one_way_mi, 1), "kind": "loop" if r["loop"] else "round trip (out and back)",
            "one_way_mi": round(one_way_mi, 2), "status": "estimated", "method": "length of the mapped line" + ("" if r["loop"] else ", doubled for out and back")}
    fields["distance"] = fs(c["src"].split("_")[0], "estimated", c["url"], dist["method"])
    usfs = [x for x in cl if x["src"] == "usfs"]
    if usfs:
        gm = sum((a.get("gis_miles") or 0) for x in usfs for a in x["attrs_list"])
        if gm:
            dist["usfs_gis_miles"] = round(gm, 2)
    off = None
    # climb
    climb = None
    prof = r.get("profile")
    if prof:
        hi, lo = max(e for _, e in prof), min(e for _, e in prof)
        climb = {"value": int(round((hi - lo) / 10.0) * 10), "high_ft": hi, "low_ft": lo, "status": "estimated", "method": "high point minus low point, USGS 3DEP 10 m"}
        fields["climb"] = fs("usgs", "estimated", "https://www.usgs.gov/3d-elevation-program", climb["method"])
    # difficulty
    diff = None
    ug = Counter(a.get("HikeDifficulty") for x in cl if x["src"] == "ugrc" for a in x["attrs_list"] if a.get("HikeDifficulty"))
    sac = Counter(x["tags"].get("sac_scale") for x in cl if x["src"].startswith("osm") and x["tags"].get("sac_scale"))
    if ug:
        v = ug.most_common(1)[0][0]
        diff = {"value": {"Beginner": "Easy", "Intermediate": "Moderate", "Advanced": "Hard"}.get(v, v), "status": "sourced", "raw": v}
        fields["difficulty"] = fs("ugrc", "sourced", SRC["ugrc"]["home"], f"HikeDifficulty = {v}")
    elif sac:
        v = sac.most_common(1)[0][0]
        m = {"hiking": "Easy", "mountain_hiking": "Moderate"}.get(v, "Hard")
        diff = {"value": m, "status": "sourced", "raw": v}
        fields["difficulty"] = fs("osm", "sourced", c["url"], f"sac_scale = {v}")
    elif climb:
        eff = dist["value"] + climb["value"] / 500.0
        diff = {"value": "Easy" if eff < 4 else "Moderate" if eff < 9 else "Hard", "status": "estimated", "method": "distance + climb/500 ft: under 4 Easy, under 9 Moderate, else Hard"}
        fields["difficulty"] = {"name": "Out N About estimate", "status": "estimated", "note": diff["method"], "license": None}
    # tags only where a source says so
    tags, dogs, season, permit, fee = [], None, None, None, None
    dog_t = Counter(x["tags"].get("dog") for x in cl if x["src"].startswith("osm") and x["tags"].get("dog"))
    na = r["napi"]
    if na and na.get("arePetsPermitted") in ("true", "false"):
        dogs = {"value": na["arePetsPermitted"] == "true", "status": "verified", "note": na.get("petsDescription") or None}
        fields["dogs"] = fs("nps_api", "verified", na["url"])
    elif dog_t:
        v = dog_t.most_common(1)[0][0]
        if v in ("yes", "leashed", "no"):
            dogs = {"value": v != "no", "leash": v == "leashed", "status": "sourced"}
            fields["dogs"] = fs("osm", "sourced", c["url"], f"dog = {v}")
    if na and na.get("season"):
        season = {"value": [s.lower() for s in na["season"]], "status": "verified"}
        fields["season"] = fs("nps_api", "verified", na["url"])
    nps_seas = [a for x in cl if x["src"] == "nps" for a in x["attrs_list"] if a.get("SEASONAL") == "Yes" and a.get("SEASDESC")]
    if nps_seas:
        tags.append("seasonal")
        fields["seasonal_note"] = fs("nps", "verified", SRC["nps"]["home"], nps_seas[0]["SEASDESC"])
    if na and na.get("isReservationRequired") == "true":
        permit = {"value": True, "status": "verified", "note": na.get("reservationDescription")}
        fields["permit"] = fs("nps_api", "verified", na["url"])
    if na and na.get("doFeesApply") in ("true", "false"):
        fee = {"value": na["doFeesApply"] == "true", "status": "verified", "note": re.sub("<[^>]+>", " ", na.get("feeDescription") or "").strip() or None}
    if na and na.get("age"):
        tags.append("kids_age_" + str(na["age"]))
    surf = Counter((a.get("SurfaceType") or "") for x in cl if x["src"] == "ugrc" for a in x["attrs_list"])
    if surf and surf.most_common(1)[0][0].lower().startswith("paved"):
        tags.append("paved")
    if any(x["src"] == "ugrc" and any(a.get("ADAAccessible") == "Yes" for a in x["attrs_list"]) for x in cl):
        tags.append("ada")
    # area label
    area = None
    for x in cl:
        if x["src"] == "nps":
            area = x["attrs_list"][0].get("UNITNAME")
            break
        if x["src"] == "ugrc" and x["attrs_list"][0].get("RecreationArea"):
            area = x["attrs_list"][0]["RecreationArea"]
    # getting there, only sourced facts
    gt = []
    if r["trailhead"] and r["trailhead"].get("name"):
        gt.append({"text": f'Start at {r["trailhead"]["name"]}.', "src": r["trailhead"]["src"]})
    if na and na.get("location"):
        gt.append({"text": "NPS location: " + re.sub("<[^>]+>", " ", na["location"]).strip(), "src": fs("nps_api", "verified", na["url"])})
    gt.append({"text": f"About {town_mi:.0f} mi straight-line from {town}." if town_mi >= 1 else f"In {town}.", "src": {"name": "Out N About estimate", "status": "estimated"}})
    # quality
    score, why = 0, []
    if r["h"]["parts"] == 1:
        score += 25; why.append("single line +25")
    elif r["h"]["gap"] <= 60:
        score += 15; why.append("joined pieces +15")
    if r["trailhead"]:
        score += 15; why.append("mapped trailhead +15")
    ag = [s for s in srcs if s in ("nps", "usfs", "ugrc")]
    if ag:
        score += 15; why.append("agency data +15")
    if len(srcs) >= 2:
        score += 15; why.append("2+ sources agree +15")
    if na:
        score += 10; why.append("NPS page +10")
    if prof:
        score += 10; why.append("elevation +10")
    if 0.5 <= dist["value"] <= 20:
        score += 10; why.append("day-hike length +10")
    hidden = list(r["hidden"])
    if not hidden and score < 40:
        hidden.append(f"low data quality (score {score})")
    sp = simplify(pts, 8)
    return {
        "id": hid, "slug": slugify(name), "name": name, "names": sorted({x["name"] for x in cl}),
        "area": area, "town": town, "town_mi": round(town_mi, 1), "state": geo.TOWNS.get(town, ("UT",))[0],
        "trailhead": {k: start[k] for k in ("lat", "lon", "name")} | {"status": start["src"]["status"]},
        "distance": dist, "climb": climb, "difficulty": diff, "dogs": dogs, "season": season, "permit": permit, "fee": fee, "tags": tags,
        "loop": r["loop"], "geometry": sp, "bbox": [min(p[0] for p in sp), min(p[1] for p in sp), max(p[0] for p in sp), max(p[1] for p in sp)],
        "profile": prof, "getting_there": gt,
        "official_url": (off or {}).get("url") or (na or {}).get("url"),
        "nps_summary": re.sub("<[^>]+>", " ", (na or {}).get("shortDescription") or "").strip() or None,
        "field_sources": fields | {"geometry": fs(c["src"].split("_")[0], "sourced", c["url"]), "trailhead": start["src"]},
        "sources": [{"src": x["src"], "name": SRC[x["src"].split("_")[0]]["name"], "url": x["url"], "label": x["name"]} for x in cl][:12]
                   + ([{"src": "nps_api", "name": SRC["nps_api"]["name"], "url": na["url"], "label": na["title"]}] if na else []),
        "quality": {"score": score, "why": why, "parts": r["h"]["parts"], "gap_m": round(r["h"]["gap"])},
        "hidden_by_default": bool(hidden), "hidden_reasons": hidden, "legacy": None, "primary_src": c["src"],
    }


def combine_same_source(cl):
    """Pieces of one trail from the same layer (split at junctions) become one candidate before chaining."""
    out, by = [], defaultdict(list)
    for c in cl:
        (out.append(c) if c["src"] == "osm_rel" else by[c["src"]].append(c))
    for src, cs in by.items():
        if len(cs) == 1:
            out.append(cs[0])
            continue
        cs.sort(key=lambda c: -c["line"].length)
        m = dict(cs[0])
        m["segs"] = [s for c in cs for s in c["segs"]]
        m["attrs_list"] = [a for c in cs for a in c.get("attrs_list", [])]
        m["tags"] = {k: v for c in cs for k, v in (c.get("tags") or {}).items()}
        m["line"] = MultiLineString([g for c in cs for g in c["line"].geoms])
        m["pieces"] = len(cs)
        out.append(m)
    return out


def dedupe(recs):
    """Hide a shown record when 60%+ of its line lies within 40 m of another shown, longer (or same-length, better) record."""
    show = [r for r in recs if not r["hidden_by_default"] and len(r["geometry"]) > 1]
    geoms = [LineString([xy(*p) for p in r["geometry"]]) for r in show]
    bufs = [g.buffer(40) for g in geoms]
    tree = STRtree(geoms)
    order = sorted(range(len(show)), key=lambda i: (-show[i]["quality"]["score"], -geoms[i].length))
    rank = {i: k for k, i in enumerate(order)}
    n = 0
    for i in range(len(show)):
        A = geoms[i]
        for j in tree.query(bufs[i]):
            j = int(j)
            if j == i or show[j]["hidden_by_default"]:
                continue
            cov = A.intersection(bufs[j]).length / A.length if A.length else 0
            if cov < 0.6:
                continue
            B = geoms[j]
            curated = show[i]["primary_src"] == "osm_rel" or show[i]["nps_summary"] or show[i]["official_url"]
            if curated and B.length > A.length * 1.5:
                continue  # a named hike that follows part of a longer trail (Angels Landing on the West Rim) stays
            if B.length > A.length * 1.15 or (B.length >= A.length / 1.15 and rank[j] < rank[i]):
                show[i]["hidden_by_default"] = True
                show[i]["hidden_reasons"].append(f'duplicate: {cov:.0%} of this line is part of "{show[j]["name"]}" ({show[j]["id"]})')
                show[i]["duplicate_of"] = show[j]["id"]
                n += 1
                break
    print("dedupe hid", n, file=sys.stderr)


def apply_official(recs, official):
    """Official figures win. Each official item goes to the best shown record (similar name, within 5 km, mapped length within 25%).
    A shown record with exactly the official name whose mapped length is off by more than 25% is hidden as a partial line."""
    for o in official:
        cands = []
        for r in recs:
            if not r["distance"] or len(r["geometry"]) < 2:
                continue
            s = max(sim(o["name"], n) for n in r["names"])
            if s >= 0.6 and hav((o["lat"], o["lon"]), (r["trailhead"]["lat"], r["trailhead"]["lon"])) < 5000:
                cands.append((r, s, abs(r["distance"]["value"] - o["distance_mi"]) / o["distance_mi"]))
        good = [c for c in cands if c[2] <= 0.25 and not c[0]["hidden_by_default"]]
        good.sort(key=lambda c: (c[2], -c[1]))
        if good:
            r = good[0][0]
            d = r["distance"]
            d.update(calc_mi=d["value"], value=o["distance_mi"], kind=o["distance_kind"], status="verified", method=None)
            r["field_sources"]["distance"] = {"name": o["by"], "url": o["url"], "license": "Public domain", "status": "verified"}
            if o.get("climb_ft") and r["climb"]:
                r["climb"].update(calc_ft=r["climb"]["value"], value=o["climb_ft"], kind=o["climb_kind"], status="verified")
                r["field_sources"]["climb"] = {"name": o["by"], "url": o["url"], "license": "Public domain", "status": "verified"}
            r["official_url"] = o["url"]
            r["quality"]["score"] = min(100, r["quality"]["score"] + 10)
            r["quality"]["why"].append("official figures +10")
        for r, s, off in cands:
            if (not good or r is not good[0][0]) and norm(o["name"]) in {norm(n) for n in r["names"]} and off > 0.25 and not r["hidden_by_default"]:
                r["hidden_by_default"] = True
                r["hidden_reasons"].append(f'mapped line is {r["distance"]["value"]} mi vs official {o["distance_mi"]} mi ({o["by"]}), likely partial')


def sanity(recs):
    """Cross-checks that hide likely partial lines (shown hikes only; nothing is changed, only hidden with a reason)."""
    n = Counter()
    for r in recs:
        if r["hidden_by_default"] or not r["distance"]:
            continue
        d = r["distance"]
        if d["status"] == "verified":
            continue
        calc = d["value"]
        names = " ".join(r["names"]).lower()
        if re.search(r"\bloop\b", names) and not r["loop"]:
            r["hidden_by_default"] = True
            r["hidden_reasons"].append("named loop but the mapped line does not close, likely partial")
            n["loop"] += 1
            continue
        lg = r.get("legacy")
        if lg and lg.get("distance_miles"):
            ld = float(lg["distance_miles"])
            if abs(ld - calc) / max(ld, 0.1) > 0.4:
                r["hidden_by_default"] = True
                r["hidden_reasons"].append(f"mapped length {calc} mi conflicts with the earlier list ({ld} mi), possible partial line")
                n["legacy_len"] += 1
                continue
            if lg.get("elevation_gain_ft") and r["climb"] and abs(lg["elevation_gain_ft"] - r["climb"]["value"]) > max(150, 0.5 * lg["elevation_gain_ft"]):
                r.setdefault("flags", []).append(f'climb estimate {r["climb"]["value"]} ft differs from the earlier list ({lg["elevation_gain_ft"]} ft)')
                n["legacy_climb_flag"] += 1
        txt = " ".join(str(x) for x in [r.get("nps_summary")] if x)
        m = re.search(r"(\d+(?:\.\d+)?)[- ](?:miles?|mi)\b", txt)
        if m:
            nm = float(m.group(1))
            if nm > 0 and min(abs(nm - calc), abs(nm - d["one_way_mi"])) / nm > 0.4:
                r["hidden_by_default"] = True
                r["hidden_reasons"].append(f"NPS text says {nm} mi, mapped line gives {calc} mi, possible partial line")
                n["nps_text"] += 1
    print("sanity hid/flagged", dict(n), file=sys.stderr)


def slugify(s, n=60):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", " and ")).strip("-")
    return s[:n].rstrip("-") or "hike"


def attach_legacy(recs):
    raw = json.load(open("/workspace/ona/data.json"))[1]
    shown = [r for r in recs]
    lines = [LineString([xy(*p) for p in r["geometry"]]) if len(r["geometry"]) > 1 else Point(*xy(*r["geometry"][0])) for r in shown]
    tree = STRtree(lines)
    matched = 0
    for t in raw:
        la, lo = t.get("trailhead_latitude"), t.get("trailhead_longitude")
        best = None
        if la and lo:
            P = Point(*xy(la, lo))
            for k in tree.query(P.buffer(3000)):
                r = shown[int(k)]
                s = max(sim(t["name"], n) for n in r["names"] + [r["name"]])
                if s >= 0.6:
                    d = lines[int(k)].distance(P)
                    key = (-(s >= 0.9), r["hidden_by_default"], d)
                    if best is None or key < best[0]:
                        best = (key, r, s, d)
        leg = {"id": t["id"], "name": t["name"], "city": t.get("city"), "status": "unverified",
               "description": t.get("description"), "difficulty": t.get("difficulty"), "distance_miles": t.get("distance_miles"),
               "elevation_gain_ft": t.get("elevation_gain_ft"), "dog_friendly": t.get("dog_friendly"), "kid_friendly": t.get("kid_friendly"),
               "best_seasons": t.get("best_seasons"), "directions_notes": t.get("directions_notes"), "safety_notes": t.get("safety_notes"),
               "fee_info": t.get("fee_info"), "requires_permit": t.get("requires_permit"), "source_name": t.get("source_name"), "source_url": t.get("source_url"),
               "trailhead": [la, lo], "slug": slugify(t["name"])}
        if best and best[1]["legacy"] is None:
            r = best[1]
            leg["match"] = {"name_similarity": round(best[2], 2), "distance_m": round(best[3])}
            r["legacy"] = leg
            r["sources"].append({"src": "legacy", "name": SRC["legacy"]["name"], "url": t.get("source_url"), "label": t["name"]})
            matched += 1
        else:
            recs.append({"id": "hk-legacy-" + t["id"][:8], "slug": slugify(t["name"]), "name": t["name"], "names": [t["name"]], "area": t.get("park_name"),
                         "town": t.get("city"), "town_mi": None, "state": None, "trailhead": {"lat": la, "lon": lo, "name": None, "status": "unverified"},
                         "distance": None, "climb": None, "difficulty": None, "dogs": None, "season": None, "permit": None, "fee": None, "tags": [],
                         "loop": None, "geometry": [], "bbox": None, "profile": None, "getting_there": [], "official_url": None, "nps_summary": None,
                         "field_sources": {}, "sources": [{"src": "legacy", "name": SRC["legacy"]["name"], "url": t.get("source_url"), "label": t["name"]}],
                         "quality": {"score": 0, "why": ["legacy only, no route geometry"], "parts": 0, "gap_m": 0},
                         "hidden_by_default": True, "hidden_reasons": ["legacy record only: no matching route found in OSM/NPS/USFS/UGRC"], "legacy": leg})
    print("legacy matched", matched, "of", len(raw), file=sys.stderr)
    return recs


def write(recs):
    from . import review
    os.makedirs(DATA, exist_ok=True)
    st = review.load_state()
    new = review.apply_state(recs, st)
    review.save_state(st)
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    attrib = {k: {"name": v["name"], "license": v["license"], "home": v["home"]} for k, v in SRC.items()}
    doc = {"generated_at": now, "count": len(recs), "attribution": attrib, "hikes": sorted(recs, key=lambda r: (-r["quality"]["score"], r["name"]))}
    tmp = os.path.join(DATA, "hikes.json.tmp")
    json.dump(doc, open(tmp, "w"))
    os.replace(tmp, os.path.join(DATA, "hikes.json"))
    n = review.write_public(DATA)
    reasons = Counter(re.sub(r"[0-9][0-9.,]*", "N", re.split(r"[:(]", x["hidden_reasons"][0])[0].strip()) for x in recs if x["hidden_by_default"])
    rep = {"generated_at": now, "total": len(recs), "shown_candidates": sum(not x["hidden_by_default"] for x in recs),
           "hidden": sum(x["hidden_by_default"] for x in recs), "hidden_reasons": reasons.most_common(),
           "new_pending": new, "public_approved": n, "legacy_matched": sum(1 for x in recs if x["legacy"] and x["geometry"]),
           "with_mapped_trailhead": sum(1 for x in recs if x["trailhead"]["status"] in ("sourced", "verified")),
           "official_figures": sum(1 for x in recs if x["distance"] and x["distance"]["status"] == "verified"),
           "difficulty_sourced": sum(1 for x in recs if x["difficulty"] and x["difficulty"]["status"] == "sourced")}
    json.dump(rep, open(os.path.join(DATA, "report.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
