"""Load and shape events, trails and sample businesses for the site."""
import json
import math
import re
import sys
from datetime import date, datetime, timedelta
from statistics import median
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

sys.path.insert(0, "/workspace/ona/pipeline")
from ona_pipeline import display, geo
from ona_pipeline.util import clean_text

from . import timeofday  # noqa: E402
from ona_pipeline.sources import SOURCES  # noqa: E402

DEN = ZoneInfo("America/Denver")
LABELS = {s["name"]: s["label"].split(" (")[0] for s in SOURCES}
CATS = {
    "music": ("Live music", "🎸", "dusk"), "theater-arts": ("Arts", "🎭", "dusk"),
    "festival": ("Festivals", "🎉", "dawn"), "market": ("Markets", "🧺", "dawn"),
    "outdoors": ("Outdoors", "🏜️", "day"), "sports": ("Sports", "🏅", "day"),
    "family-kids": ("Family", "👨‍👩‍👧", "sage"), "food-drink": ("Food & drink", "🌮", "dawn"),
    "learning": ("Classes", "📚", "sage"), "holiday": ("Holiday", "🎄", "sage"),
    "community": ("Community", "🤝", "day"), "civic": ("Civic", "🏛️", "sage"),
}
EXTRA_IN_AREA = {"Duck Creek Village": ("UT", "America/Denver")}  # Kane County, UT
BBOX = (35.8, 38.6, -115.3, -110.8)


def slugify(s, n=60):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", " and ")).strip("-")
    return s[:n].rstrip("-")


def nodash(s):
    if not s:
        return s
    return s.replace(" \u2014 ", ", ").replace("\u2014", ", ").replace(" \u2013 ", " to ").replace("\u2013", "-")


def utc_stamp(s, all_day):
    if all_day or len(s) == 10:
        return s.replace("-", "")
    return datetime.fromisoformat(s).astimezone(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")


def weekend(today):
    if today.weekday() == 5:
        fri = today - timedelta(days=1)
    elif today.weekday() == 6:
        fri = today - timedelta(days=2)
    else:
        fri = today + timedelta(days=(4 - today.weekday()) % 7)
    return fri, fri + timedelta(days=2)


def load_events(path, now):
    doc = json.load(open(path))
    fri, sun = weekend(now.date())
    out = []
    for ev in doc["events"]:
        if ev.get("review_status") != "approved" or ev.get("hidden_by_default"):
            continue
        end = ev.get("end") or ev["start"]
        end_dt = datetime.fromisoformat(end) if len(end) > 10 else datetime.combine(date.fromisoformat(end), datetime.max.time(), DEN)
        if end_dt < now:
            continue
        w = display.when(ev)
        ev = dict(ev)
        v = clean_text(ev.get("venue") or "").replace("\n", ", ")
        ev["venue"] = v if len(v) <= 90 else ""  # some feeds paste HTML blobs into the location field
        cat = CATS.get(ev["category"], CATS["community"])
        town = ev.get("town") if ev.get("town") and "area" not in ev["town"] else None
        place = ", ".join(x for x in (ev.get("venue"), town, ev.get("state")) if x)
        # location_quality comes from pipeline/ona_pipeline/geocode.py; older files without it: coords = exact, none = town_only
        loc_q = ev.get("location_quality") or ("exact" if ev.get("lat") and ev.get("lon") else ("town_only" if town else "none"))
        if loc_q not in ("exact", "address"):
            ev["lat"] = ev["lon"] = None   # never draw a precise-looking pin for a town-only location
        dest = f'{ev["lat"]},{ev["lon"]}' if ev.get("lat") and ev.get("lon") else place
        iend = ev.get("end")
        if ev["all_day"]:
            base = iend if iend and len(iend) == 10 else ev["start"][:10]
            iend = (date.fromisoformat(base) + timedelta(days=1)).isoformat()
        fetched = datetime.fromisoformat(ev["fetched_at"]).astimezone(DEN)
        tod, tod_info = timeofday.classify(ev)
        slug = f'{slugify(ev["title"], 50)}-{ev["id"].split("-")[-1][:8]}'
        out.append({
            "id": ev["id"], "slug": slug, "path": f"/e/{slug}/", "title": ev["title"],
            "desc": nodash((ev.get("description") or "")[:600]),
            "zone": w["zone"], "day": w["day"], "day_long": w["day_long"], "time": w["time"], "range": w["range"],
            "short": w["short"], "date": w["date_key"], "hour": w["hour"], "tz": ev["timezone"],
            "weekend": fri.isoformat() <= w["date_key"] <= sun.isoformat(),
            "venue": ev.get("venue") or "", "town": town or "", "state": ev.get("state") or "", "place": place,
            "lat": ev.get("lat"), "lon": ev.get("lon"), "loc_q": loc_q,
            "approx_lat": ev.get("approx_lat") if loc_q == "town_only" else None, "approx_lon": ev.get("approx_lon") if loc_q == "town_only" else None,
            "cat": ev["category"], "cat_label": cat[0], "emoji": cat[1], "scene": tod, "tod": tod_info,
            "free": ev.get("free") is True, "family": ev["category"] == "family-kids",
            "url": ev["url"], "url_kind": ev.get("url_kind"), "auto_demo": ev.get("review_mode") in ("auto", "auto_demo"), "source": LABELS.get(ev["source"], ev["source"]),
            "source_key": ev["source"],
            "fetched": f"{fetched:%b} {fetched.day}, " + fetched.strftime("%I:%M %p").lstrip("0") + f" {fetched.tzname()}",
            "ics": {"start": utc_stamp(ev["start"], ev["all_day"]), "end": utc_stamp(iend, ev["all_day"]) if iend else None,
                    "all_day": ev["all_day"], "location": place},
            "directions": "https://www.google.com/maps/dir/?api=1&destination=" + quote_plus(dest) if dest else None,
        })
    out.sort(key=lambda e: (e["ics"]["start"], e["title"]))
    return out, (fri, sun)


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def load_trails(path="/workspace/ona/data.json"):
    raw = json.load(open(path))[1]
    by_city = {}
    for t in raw:
        if t.get("trailhead_latitude") and t.get("trailhead_longitude"):
            by_city.setdefault(t["city"], []).append((t["trailhead_latitude"], t["trailhead_longitude"]))
    kept, dropped, seen = [], [], set()
    for t in raw:
        lat, lon, city = t.get("trailhead_latitude"), t.get("trailhead_longitude"), t.get("city")
        in_area = city in geo.TOWNS or city in EXTRA_IN_AREA
        reason = None
        if not in_area:
            reason = f"outside service area ({city})"
        elif not (lat and lon) or not (BBOX[0] <= lat <= BBOX[1] and BBOX[2] <= lon <= BBOX[3]):
            reason = f"bad coordinates ({lat}, {lon})"
        elif len(by_city.get(city, [])) >= 3:
            c = (median(p[0] for p in by_city[city]), median(p[1] for p in by_city[city]))
            if _km((lat, lon), c) > 45:
                reason = f"coordinates {(_km((lat, lon), c)):.0f} km from other {city} trails, check"
        if reason:
            dropped.append({"name": t["name"], "city": city, "reason": reason})
            continue
        slug = slugify(t["name"])
        if slug in seen:
            slug += "-" + t["id"][:4]
        seen.add(slug)
        tz = geo.TOWNS.get(city, EXTRA_IN_AREA.get(city, ("UT", "America/Denver")))[1]
        diff = (t.get("difficulty") or "").capitalize()
        bring = [nodash(x.strip(" .")) for x in re.split(r"[,;.]\s+(?=[A-Za-z])", t.get("what_to_bring") or "") if x.strip(" .")]
        bring = [b[0].upper() + b[1:] for b in bring if len(b) > 2][:7]
        safety = nodash(t.get("safety_notes") or "")
        shade = None
        m = re.search(r"([^.]*\bshade\b[^.]*)\.", safety, re.I) or re.search(r"([^.]*\bshade\b[^.]*)\.", t.get("description") or "", re.I)
        if m:
            shade = m.group(1).strip()
        kept.append({
            "id": t["id"], "slug": slug, "path": f"/t/{slug}/", "name": nodash(t["name"]),
            "park": nodash(t.get("park_name") or ""), "city": city, "tz": tz,
            "lat": lat, "lon": lon, "difficulty": diff, "diff_key": (t.get("difficulty") or "").lower(),
            "miles": t.get("distance_miles"), "gain": t.get("elevation_gain_ft"),
            "duration": nodash(t.get("estimated_duration") or ""), "type": (t.get("trail_type") or "").replace("_", " "),
            "desc": nodash(t.get("description") or ""), "highlights": nodash(t.get("highlights") or ""),
            "parking": nodash(t.get("directions_notes") or ""), "address": t.get("trailhead_address") or "",
            "best_time": nodash(t.get("best_time_of_day") or ""), "seasons": t.get("best_seasons") or [],
            "crowd": t.get("crowd_level") or "", "dogs": t.get("dog_friendly"), "kids": t.get("kid_friendly"),
            "stroller": t.get("stroller_accessible"), "wheelchair": t.get("wheelchair_accessible"),
            "permit": t.get("requires_permit"), "fee": nodash(t.get("fee_info") or ""),
            "bring": bring, "safety": safety, "shade": shade,
            "source_name": t.get("source_name") or "", "source_url": t.get("source_url") or "",
            "directions": f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}",
        })
    kept.sort(key=lambda x: (x["city"], x["name"]))
    return kept, dropped


def load_businesses(path):
    doc = json.load(open(path))
    out = []
    for b in doc["businesses"]:
        b = dict(b, path=f'/b/{b["slug"]}/', sample=True)
        out.append(b)
    return out, doc["_note"]
