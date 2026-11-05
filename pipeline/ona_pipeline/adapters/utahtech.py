"""Utah Tech University public events (LiveWhale RSS).

Feed: https://calendar.utahtech.edu/rss/public_events/
Items carry title, start (pubDate), and building/room, but no per-event link
and no end time, so url points at the public events listing (url_kind=listing).

Also reads the full calendar feed (https://calendar.utahtech.edu/live/rss/events/,
about 150 items, two to three weeks ahead) and keeps only the public-facing
groups: Arts And Culture, Athletics and Public Events. Student club meetings,
tabling and employee items are skipped.
"""
from datetime import datetime
from email.utils import parsedate_to_datetime

import feedparser

from .. import schema, util

FEED = "https://calendar.utahtech.edu/rss/public_events/"
LISTING = "https://calendar.utahtech.edu/feeds/public_events/"


FULL = "https://calendar.utahtech.edu/live/rss/events/"
FULL_KEEP = {"arts and culture", "athletics", "public events"}


def fetch(cfg, ctx):
    entries, seen = [], set()
    for feed, full in ((cfg.get("feed", FEED), False), (cfg.get("full_feed", FULL), True)):
        f = feedparser.parse(util.get(feed).content)
        for it in f.entries:
            tags = {t.get("term", "").strip().lower() for t in it.get("tags", [])}
            if full and not tags & FULL_KEEP:
                continue
            key = (it.get("title"), it.get("published"))
            if key in seen:
                continue
            seen.add(key)
            entries.append(it)
    events, problems = [], []
    for it in entries:
        try:
            start = parsedate_to_datetime(it.get("published"))
        except Exception:  # noqa: BLE001
            problems.append(f"{it.get('id')}: bad date")
            continue
        room = util.clean_text(it.get("summary"))
        venue = room.split(" Room:")[0].strip() if room and "No description" not in room else ""
        link = it.get("link") or ""
        per_event = link.startswith("http") and "/event/" in link
        ev, prob = schema.build(source=cfg["name"], source_event_id=it.get("id"), title=it.get("title"),
                                start=start, all_day=False, description=room if venue else "",
                                venue=venue, address="Utah Tech University, St. George, UT",
                                source_categories=[t.get("term") for t in it.get("tags", [])],
                                url=link if per_event else LISTING,
                                url_kind="event_page" if per_event else "listing",
                                default_town="St. George")
        (events.append(ev) if ev else problems.append(prob))
    return {"events": events, "problems": problems, "raw_count": len(entries), "method": "rss x2 (public + full, filtered)",
            "endpoint": cfg.get("feed", FEED)}
