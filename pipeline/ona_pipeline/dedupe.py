"""Cross-source dedupe: normalized title + local start date + fuzzy venue/town."""
from collections import defaultdict
from . import geocode
from difflib import SequenceMatcher

from . import util
from .sources import PRIORITY


def _sim(a, b):
    return SequenceMatcher(None, a, b).ratio()


def _venue_ok(a, b):
    va, vb = util.norm_title(a.get("venue") or ""), util.norm_title(b.get("venue") or "")
    if not va or not vb:
        return a.get("town") == b.get("town") or not a.get("town") or not b.get("town")
    return _sim(va, vb) >= 0.6 or va in vb or vb in va or a.get("town") == b.get("town")


def _title_ok(a, b):
    ta, tb = util.norm_title(a["title"]), util.norm_title(b["title"])
    if not ta or not tb:
        return False
    return ta == tb or _sim(ta, tb) >= 0.85 or (min(len(ta), len(tb)) >= 12 and (ta in tb or tb in ta))


_STOP = {"annual", "event", "events", "city", "night", "program", "celebration", "with", "from", "free", "show",
         "presents", "featuring", "live", "join", "utah", "george", "washington", "hurricane", "cedar", "ivins"}


def _same_slot(a, b):
    """Same exact start time and town, and the titles share two real words (or one long one).

    Catches a city listing and a tourism listing of one event worded differently, e.g.
    "Veterans Day Parade & Program" vs "Washington City Veterans Day Celebration 2026".
    """
    if a["all_day"] or b["all_day"] or a["start"] != b["start"] or not a.get("town") or a.get("town") != b.get("town"):
        return False
    wa = {w for w in util.norm_title(a["title"]).split() if len(w) >= 4 and w not in _STOP}
    wb = {w for w in util.norm_title(b["title"]).split() if len(w) >= 4 and w not in _STOP}
    shared = wa & wb
    if len(shared) >= 2:
        return True
    # one shared long word is only enough when the venues agree too (not just the town)
    va, vb = util.norm_title(a.get("venue") or ""), util.norm_title(b.get("venue") or "")
    venues_agree = (not va or not vb or _sim(va, vb) >= 0.6 or va in vb or vb in va)
    generic = {"christmas", "holiday", "holidays", "halloween", "thanksgiving", "concert", "festival", "market",
               "movie", "movies", "theater", "theatre", "music", "series"}
    return any(len(w) >= 6 and w not in generic for w in shared) and venues_agree


def dedupe(events):
    by_date = defaultdict(list)
    for ev in events:
        by_date[(ev["start"] or "")[:10]].append(ev)
    out, merges = [], []
    for _, group in by_date.items():
        group.sort(key=lambda e: -PRIORITY.get(e["source"], 0))
        winners = []
        for ev in group:
            dup = next((w for w in winners if w["source"] != ev["source"] and ((_title_ok(w, ev) and _venue_ok(w, ev)) or _same_slot(w, ev))), None)
            if dup is None:
                winners.append(ev)
                continue
            dup["also_listed_on"].append({"source": ev["source"], "url": ev["url"], "id": ev["id"], "title": ev["title"]})
            for f in ("description", "free", "cost", "external_url", "venue", "address"):
                if not dup.get(f) and ev.get(f):
                    dup[f] = ev[f]
            # keep the best location of the two (geocode.locate_all ran before dedupe and set location_quality)
            if geocode.better(ev, dup) or (dup.get("lat") is None and ev.get("lat") is not None and "location_quality" not in dup):
                for f in ("lat", "lon", "approx_lat", "approx_lon", "location_quality"):
                    dup[f] = ev.get(f)
                dup["location_source"] = f"duplicate ({ev['source']}): {ev.get('location_source') or 'source feed'}"
                dup["location_flags"] = (dup.get("location_flags") or []) + ev.get("location_flags", [])
            merges.append((dup["id"], ev["id"]))
        out += winners
    out.sort(key=lambda e: (e["start"] or "", e["title"]))
    return out, merges
