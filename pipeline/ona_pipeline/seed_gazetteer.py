"""Seed / refresh pipeline/data/venue_gazetteer.json from venues seen in events.json.
Each venue gets candidates from: source feed coords, Census geocode of its street address, Nominatim by venue name + town.
status=verified only when two independent candidates agree within 2 km (chosen point: Nominatim venue > Census > source).
Entries a person edited (hand_checked: true) are never overwritten.  python -m ona_pipeline.seed_gazetteer"""
import json, os, re
from collections import defaultdict
from .geocode import (DATA, GAZ_PATH, STATE_NAMES, SOURCE_DEFAULT_VENUE, Geocoder, km, norm_venue, street_address, in_bbox)

AGREE_KM = 2.0


def main():
    evs = json.load(open(os.path.join(DATA, "backup-locations", "events.json")))["events"]
    old = json.load(open(GAZ_PATH)) if os.path.exists(GAZ_PATH) else {"venues": []}
    keep = {norm_venue(v["name"]): v for v in old["venues"] if v.get("hand_checked")}
    by = defaultdict(list)
    for e in evs:
        v = e.get("venue") or SOURCE_DEFAULT_VENUE.get(e["source"])
        if v and len(norm_venue(v)) > 3 and not norm_venue(v)[0].isdigit() and not re.fullmatch(r"[a-z ]+ (ut|az|nv)( \d{5})?", norm_venue(v)):
            by[norm_venue(v)].append(e)
    geo = Geocoder()
    out = []
    for key, es in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if key in keep:
            out.append(keep[key]); continue
        e0 = es[0]
        name = (e0.get("venue") or SOURCE_DEFAULT_VENUE.get(e0["source"])).split(",")[0].split(" - ")[0].strip()
        cands = []
        for e in es:
            if e.get("lat") is not None and in_bbox(e["lat"], e["lon"]):
                cands.append({"via": f"source:{e['source']}", "lat": e["lat"], "lon": e["lon"]})
        seen = set()
        for e in es:
            a = street_address(e)
            if a and a not in seen:
                seen.add(a)
                r = geo.census(a)
                if r and "lat" in r:
                    cands.append({"via": "census", "lat": r["lat"], "lon": r["lon"], "q": a, "matched": r["matched"]})
                break
        q = f"{name}, {e0.get('town')}, {STATE_NAMES.get(e0.get('state') or 'UT', 'Utah')}"
        r = geo.nominatim(q)
        if r and "lat" in r and in_bbox(r["lat"], r["lon"]):
            cands.append({"via": "nominatim", "lat": r["lat"], "lon": r["lon"], "q": q, "matched": r["matched"], "osm": f"{r['osm_class']}/{r['osm_type']}"})
        # dedupe source candidates at the same point
        uniq = []
        for c in cands:
            if not any(u["via"] == c["via"] and km((u["lat"], u["lon"]), (c["lat"], c["lon"])) < 0.05 for u in uniq):
                uniq.append(c)
        best, status = None, "needs_check"
        for pref in ("nominatim", "census", "source"):
            for c in uniq:
                if c["via"].startswith(pref):
                    agree = [o for o in uniq if o is not c and o["via"].split(":")[0] != c["via"].split(":")[0]
                             and km((o["lat"], o["lon"]), (c["lat"], c["lon"])) <= AGREE_KM]
                    if agree:
                        best, status = c, "verified"; break
            if best:
                break
        ent = {"name": name, "town": e0.get("town"), "events": len(es), "status": status, "hand_checked": False,
               "candidates": uniq}
        if best:
            ent.update(lat=round(best["lat"], 6), lon=round(best["lon"], 6), chosen=best["via"])
        out.append(ent)
        geo.save()
    have = {norm_venue(v["name"]) for v in out}
    out += [v for k, v in keep.items() if k not in have]
    json.dump({"note": "Venue -> point. Only status=verified entries are used. Set hand_checked=true after a person checks one; "
               "it is then never overwritten. Seeded by ona_pipeline.seed_gazetteer.", "venues": out}, open(GAZ_PATH, "w"), indent=1)
    from collections import Counter
    print(Counter(v["status"] for v in out), geo.calls)


if __name__ == "__main__":
    main()
