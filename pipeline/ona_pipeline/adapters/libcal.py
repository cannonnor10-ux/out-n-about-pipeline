"""Washington County Library System (Springshare LibCal) public iCal, one feed per branch.

Feed: https://washco.libcal.com/ical_subscribe.php?src=p&cid=<calendar id>
Each event has its own page (https://washco.libcal.com/event/<id>). Only the
"Free Library Program" category is kept: "Community Event" and "Study" are room
bookings by outside groups, "Library Staff" is internal, "Special" is closures.
robots.txt asks for Crawl-delay: 10, which util.get honors.
"""
import re

from . import ical_common

BRANCHES = {  # LibCal calendar id -> town of the branch
    "9127": "St. George", "9130": "Washington City", "9128": "Hurricane", "9129": "Santa Clara",
    "9133": "Springdale", "9131": "Enterprise", "9132": "New Harmony", "9134": "Hildale",
}
KEEP_CATS = {"free library program"}
DROP = re.compile(r"do not sch|^closed|staff meeting|^study$", re.I)


def fetch(cfg, ctx):
    base = cfg.get("base", "https://washco.libcal.com")
    events, problems, raw = [], [], 0

    def keep(c, cats):
        title = str(c.get("SUMMARY") or "").strip()
        return bool({x.strip().lower() for x in cats} & KEEP_CATS) and not DROP.search(title)

    for cid, town in BRANCHES.items():
        url = f"{base}/ical_subscribe.php?src=p&cid={cid}"
        try:
            res = ical_common.fetch_ics(cfg["name"], url, default_town=town, keep=keep,
                                        window_days=cfg.get("window_days", 60))
        except Exception as ex:  # noqa: BLE001
            problems.append(f"branch {cid} ({town}) failed: {ex}")
            continue
        raw += res["raw_count"]
        problems += res["problems"]
        for ev in res["events"]:
            # LOCATION is "Washington Community Room, Washington": the branch decides the town
            ev["town"], ev["town_source"] = town, "library branch"
            ev["venue"] = f"{ev['venue']} ({town} Library)" if ev.get("venue") else f"{town} Library"
            events.append(ev)
    return {"events": events, "problems": problems, "raw_count": raw, "method": f"ical x{len(BRANCHES)} branches",
            "endpoint": f"{base}/ical_subscribe.php"}
