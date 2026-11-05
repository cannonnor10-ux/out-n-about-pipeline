"""Event location step: give every event the best coordinates we can justify, and say how good they are.

Priority (first that passes checks wins):
  1. source-provided coords        (checked against bbox, the event's town, and the venue gazetteer)
  2. coords from a merged duplicate (dedupe passes the best one through, see dedupe.py)
  3. venue gazetteer               (pipeline/data/venue_gazetteer.json, hand-checked, address-verified)
  4. street address geocode        (US Census first, then Nominatim at <=1 req/s), cached
  5. town centroid                 (last resort; stored as approx_lat/approx_lon, never as lat/lon)

location_quality: exact (venue / rooftop) | address (street geocode) | town_only | none
Anything outside COVERAGE_BBOX or > MAX_TOWN_KM from the stated town is rejected and flagged.
Coordinates are never invented: every value comes from a source feed, a geocoder, or the gazetteer.
Run standalone on the current events file:  python -m ona_pipeline.geocode [--offline]
"""
import json, math, os, re, sys, time, urllib.parse, urllib.request

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
CACHE_PATH = os.path.join(DATA, "geocode_cache.json")
GAZ_PATH = os.path.join(DATA, "venue_gazetteer.json")
COVERAGE_BBOX = (35.0, 40.2, -115.3, -109.0)   # lat_min, lat_max, lon_min, lon_max: south half of UT + N AZ + NV edge
MAX_TOWN_KM = 25.0
SOURCE_VS_VENUE_KM = 3.0                          # source coords further than this from a verified venue are distrusted
UA = "OutNAbout-events-pipeline/1.0 (pivottrue@mail.grokbot.com)"
RANK = {"exact": 3, "address": 2, "town_only": 1, "none": 0}
STATE_NAMES = {"UT": "Utah", "AZ": "Arizona", "NV": "Nevada"}
# venue defaults for sources whose feed omits the venue (single-venue sources)
SOURCE_DEFAULT_VENUE = {"tuacahn": "Tuacahn Amphitheatre and Center for the Arts"}


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def in_bbox(lat, lon):
    return lat is not None and lon is not None and COVERAGE_BBOX[0] <= lat <= COVERAGE_BBOX[1] and COVERAGE_BBOX[2] <= lon <= COVERAGE_BBOX[3]


def norm_venue(s):
    s = (s or "").lower()
    s = re.split(r",| - |\s>\s|\(", s)[0]
    s = re.sub(r"[^a-z0-9 ]+", " ", s.replace("&", " and "))
    s = re.sub(r"\b(the|saint)\b", lambda m: "st" if m.group(1) == "saint" else "", s)
    return re.sub(r"\s+", " ", s).strip()


_STREET = re.compile(r"\b(\d{1,5}\s+(?:[NSEW]\.?\s+|North\s+|South\s+|East\s+|West\s+)?[\w.' ]{1,40}?"
                     r"(?:St|Street|Rd|Road|Dr|Drive|Ave|Avenue|Blvd|Boulevard|Pkwy|Parkway|Way|Ln|Lane|Cir|Circle|Ct|"
                     r"Hwy|Highway|Loop|Trail|Tabernacle|Main|North|South|East|West|[NSEW])\b\.?)", re.I)


def street_address(ev):
    """A geocodable one-line street address built only from text in the event, or None."""
    for txt in (ev.get("address"), ev.get("venue")):
        m = _STREET.search(txt or "")
        if m:
            town = ev.get("town") or ""
            st = ev.get("state") or "UT"
            zm = re.search(r"\b(8[4-9]\d{3})\b", txt)
            return f"{m.group(1).strip()}, {town}, {st}" + (f" {zm.group(1)}" if zm else "")
    return None


class Geocoder:
    def __init__(self, offline=False):
        self.offline = offline
        self.cache = json.load(open(CACHE_PATH)) if os.path.exists(CACHE_PATH) else {}
        self._last_nom = 0.0
        self.calls = {"census": 0, "nominatim": 0}

    def save(self):
        with open(CACHE_PATH, "w") as f:
            json.dump(self.cache, f, indent=1, sort_keys=True)

    def _get(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)

    def census(self, one_line):
        key = "census|" + one_line.lower()
        if key in self.cache or self.offline:
            return self.cache.get(key)
        url = ("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?benchmark=Public_AR_Current&format=json&address="
               + urllib.parse.quote(one_line))
        res = None
        try:
            self.calls["census"] += 1
            m = self._get(url)["result"]["addressMatches"]
            if m:
                res = {"lat": m[0]["coordinates"]["y"], "lon": m[0]["coordinates"]["x"], "matched": m[0]["matchedAddress"]}
        except Exception as ex:  # noqa: BLE001  network errors are not cached
            return {"error": str(ex)[:120]}
        self.cache[key] = res
        return res

    def nominatim(self, q):
        key = "nominatim|" + q.lower()
        if key in self.cache or self.offline:
            return self.cache.get(key)
        wait = 1.05 - (time.time() - self._last_nom)
        if wait > 0:
            time.sleep(wait)
        url = "https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=us&q=" + urllib.parse.quote(q)
        res = None
        try:
            self.calls["nominatim"] += 1
            r = self._get(url)
            if r:
                res = {"lat": float(r[0]["lat"]), "lon": float(r[0]["lon"]), "matched": r[0].get("display_name", "")[:160],
                       "osm_class": r[0].get("class"), "osm_type": r[0].get("type")}
        except Exception as ex:  # noqa: BLE001
            return {"error": str(ex)[:120]}
        finally:
            self._last_nom = time.time()
        self.cache[key] = res
        return res

    def town(self, town, state):
        if not town or "area" in town.lower():
            return None
        q = f"{town}, {STATE_NAMES.get(state or 'UT', state or 'Utah')}"
        r = self.nominatim(q)
        return r if r and "lat" in r else None

    def address(self, one_line):
        r = self.census(one_line)
        if r and "lat" in r:
            return dict(r, via="census")
        r = self.nominatim(one_line)
        if r and "lat" in r:
            return dict(r, via="nominatim")
        return None


HAND_PATH = os.path.join(DATA, "venue_gazetteer_hand.json")


def load_gazetteer():
    out = {}
    vs = []
    for p in (GAZ_PATH, HAND_PATH):          # hand-checked file last, so it wins
        if os.path.exists(p):
            vs += json.load(open(p)).get("venues", [])
    for v in vs:
        if v.get("status") == "verified":
            for k in [v["name"]] + v.get("aliases", []):
                out[norm_venue(k)] = v
    return out


def _check(lat, lon, town_pt):
    """Return a reason string if these coords must be rejected, else None."""
    if not in_bbox(lat, lon):
        return f"outside coverage box ({lat}, {lon})"
    if town_pt and km((lat, lon), (town_pt["lat"], town_pt["lon"])) > MAX_TOWN_KM:
        return f"{km((lat, lon), (town_pt['lat'], town_pt['lon'])):.0f} km from stated town"
    return None


def locate(ev, gz, geo):
    """Set lat/lon, approx_lat/approx_lon, location_quality, location_source, location_flags on one event."""
    flags = []
    town_pt = geo.town(ev.get("town"), ev.get("state"))
    venue = ev.get("venue") or SOURCE_DEFAULT_VENUE.get(ev.get("source"), "")
    g = gz.get(norm_venue(venue)) if venue else None
    if g and g.get("town") and ev.get("town") and g["town"] != ev["town"]:
        g = None   # same venue name in another town (e.g. a hotel chain)
    src = (ev.get("lat"), ev.get("lon")) if ev.get("lat") is not None and ev.get("lon") is not None else None
    src_from = ev.get("location_source") if ev.get("location_source", "").startswith("duplicate") else "source feed"
    choice = None
    if src:
        bad = _check(src[0], src[1], town_pt)
        if not bad and g and km(src, (g["lat"], g["lon"])) > SOURCE_VS_VENUE_KM:
            bad = f"{km(src, (g['lat'], g['lon'])):.1f} km from verified venue '{g['name']}'"
        if bad:
            flags.append(f"rejected {src_from} coords: {bad}")
        else:
            choice = (src[0], src[1], "exact" if venue else "address", src_from)
    if not choice and g:
        bad = _check(g["lat"], g["lon"], town_pt)
        if bad:
            flags.append(f"gazetteer '{g['name']}' rejected: {bad}")
        else:
            choice = (g["lat"], g["lon"], "exact", f"venue gazetteer: {g['name']}")
    if not choice:
        addr = street_address(ev)
        if addr:
            r = geo.address(addr)
            if r:
                bad = _check(r["lat"], r["lon"], town_pt)
                if bad:
                    flags.append(f"geocode of '{addr}' rejected: {bad}")
                else:
                    choice = (r["lat"], r["lon"], "address", f"{r['via']} geocode: {addr}")
    for k in ("approx_lat", "approx_lon"):
        ev.pop(k, None)
    if choice:
        ev["lat"], ev["lon"] = round(choice[0], 6), round(choice[1], 6)
        ev["location_quality"], ev["location_source"] = choice[2], choice[3]
    else:
        ev["lat"] = ev["lon"] = None
        if town_pt:
            ev["approx_lat"], ev["approx_lon"] = round(town_pt["lat"], 4), round(town_pt["lon"], 4)
            ev["location_quality"], ev["location_source"] = "town_only", f"town centroid: {ev.get('town')}"
        else:
            ev["location_quality"], ev["location_source"] = "none", "no usable location"
    ev["location_flags"] = flags
    return ev


def locate_all(events, offline=False):
    geo = Geocoder(offline=offline)
    gz = load_gazetteer()
    for ev in events:
        locate(ev, gz, geo)
    geo.save()
    return geo.calls


def better(a, b):
    """True if event a carries a better location than event b (used by dedupe)."""
    return RANK.get(a.get("location_quality"), 0) > RANK.get(b.get("location_quality"), 0)


def report(events, path_md, path_json, calls=None):
    from collections import Counter
    q = Counter(e.get("location_quality", "none") for e in events)
    town_only = Counter((e.get("venue") or SOURCE_DEFAULT_VENUE.get(e["source"]) or "(no venue)", e.get("town"))
                        for e in events if e.get("location_quality") in ("town_only", "none"))
    sus = [{"id": e["id"], "title": e["title"], "venue": e.get("venue"), "town": e.get("town"), "flags": e["location_flags"],
            "now": e.get("location_quality")} for e in events if e.get("location_flags")]
    rep = {"counts": dict(q), "total": len(events), "geocoder_calls": calls or {},
           "top_town_only_venues": [{"venue": v, "town": t, "events": n} for (v, t), n in town_only.most_common(25)],
           "suspicious": sus}
    json.dump(rep, open(path_json, "w"), indent=1)
    L = ["# Event locations report", "", f"Events: {len(events)}", ""]
    L += [f"- {k}: {q.get(k, 0)}" for k in ("exact", "address", "town_only", "none")]
    L += ["", "## Venues most often town_only / none", ""] + [f"- {n} x {v} ({t})" for (v, t), n in town_only.most_common(25)]
    seen = set()
    L += ["", "## Suspicious (rejected coordinates, one line per venue + reason)", ""]
    for s in sus:
        k = (s["venue"], tuple(s["flags"]))
        if k in seen:
            continue
        seen.add(k)
        L.append(f"- {s['venue']} ({s['town']}): {'; '.join(s['flags'])} -> now {s['now']} (e.g. {s['title']})")
    open(path_md, "w").write("\n".join(L) + "\n")
    return rep


def main(argv=None):
    argv = argv or sys.argv[1:]
    p = os.path.join(DATA, "events.json")
    doc = json.load(open(p))
    calls = locate_all(doc["events"], offline="--offline" in argv)
    json.dump(doc, open(p, "w"), indent=1)
    pubp = os.path.join(DATA, "events_public.json")
    if os.path.exists(pubp):
        by = {e["id"]: e for e in doc["events"]}
        pub = json.load(open(pubp))
        pub["events"] = [by.get(e["id"], e) for e in pub["events"]]
        json.dump(pub, open(pubp, "w"), indent=1)
    rep = report(doc["events"], os.path.join(DATA, "locations_report.md"), os.path.join(DATA, "locations_report.json"), calls)
    print(json.dumps({"counts": rep["counts"], "calls": calls, "suspicious": len(rep["suspicious"])}))


if __name__ == "__main__":
    main()
