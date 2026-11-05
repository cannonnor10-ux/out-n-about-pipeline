"""Any public iCal feed: Tockify (Ivins), Google Calendar public iCal (Dixie Center),
The Events Calendar iCal export (Page Chamber) and similar.

cfg keys: feed, listing_url (for items with no URL), default_town, window_days,
max_per_uid (cap dates of one repeating series), drop_title (regex of titles to skip).
"""
import re

from . import ical_common


def fetch(cfg, ctx):
    drop = re.compile(cfg["drop_title"], re.I) if cfg.get("drop_title") else None

    def keep(c, cats):
        return not (drop and drop.search(str(c.get("SUMMARY") or "")))

    res = ical_common.fetch_ics(cfg["name"], cfg["feed"], default_town=cfg.get("default_town"),
                                listing_url=cfg.get("listing_url"), keep=keep,
                                window_days=cfg.get("window_days", 180), max_per_uid=cfg.get("max_per_uid"))
    for ev in res["events"]:
        ev["title"] = ev["title"].strip()
    res["method"] = "ical"
    return res
