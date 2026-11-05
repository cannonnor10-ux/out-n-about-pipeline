"""Coverage, date and civic filters."""
from datetime import datetime

from . import geo, util

UNSPECIFIED = "Greater Zion area (venue not given)"


def apply(events, cfg_by_source, now=None):
    now = now or util.now_utc()
    kept, dropped = [], {"past": 0, "outside_area": 0, "no_location": 0}
    for ev in events:
        cfg = cfg_by_source[ev["source"]]
        # 1) past
        endi = util.end_instant(ev["_start_obj"], ev["_end_obj"], ev["all_day"])
        if endi and endi < now:
            dropped["past"] += 1
            continue
        # 2) coverage
        if ev["town"] not in geo.TOWNS:
            if geo.is_outside(ev["_loc_text"]):
                dropped["outside_area"] += 1
                continue
            if cfg.get("regional"):
                ev["town"], ev["town_source"], ev["state"] = UNSPECIFIED, "regional source", "UT"
            else:
                dropped["no_location"] += 1
                continue
        elif ev.get("town_source") == "source default" and geo.is_outside(ev["_loc_text"]):
            dropped["outside_area"] += 1
            continue
        # 3) civic tagging: city calendars get a stricter meeting check; civic items are hidden by default
        if not ev["is_civic"] and cfg.get("civic_source"):
            r = util.civic_reason(ev["title"], ev["source_categories"], civic_source=True)
            if r:
                ev["is_civic"], ev["civic_reason"], ev["category"] = True, r, "civic"
        if ev["is_civic"]:
            ev["hidden_by_default"] = True
        kept.append(ev)
    return kept, dropped
