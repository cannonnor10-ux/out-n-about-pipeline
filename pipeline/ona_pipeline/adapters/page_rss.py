"""City of Page, AZ RSS (https://cityofpage.org/feed/).

This is a WordPress news feed, not a calendar: items have a publish date but no
structured event date. We never guess event dates from news text, so these items
go to announcements.json for a human to turn into events (or not), and produce
zero events on their own.
"""
from email.utils import parsedate_to_datetime

import feedparser

from .. import util

FEED = "https://cityofpage.org/feed/"


def fetch(cfg, ctx):
    f = feedparser.parse(util.get(cfg.get("feed", FEED)).content)
    ann = []
    for it in f.entries:
        try:
            pub = parsedate_to_datetime(it.get("published")).isoformat()
        except Exception:  # noqa: BLE001
            pub = None
        ann.append({"source": cfg["name"], "title": util.clean_text(it.get("title")), "url": it.get("link"),
                    "published": pub, "summary": util.clean_text(it.get("summary"), 300), "town": "Page",
                    "timezone": "America/Phoenix",
                    "note": "news item, no structured event date; needs human review to become an event"})
    return {"events": [], "announcements": ann, "problems": [], "raw_count": len(f.entries), "method": "rss (news)",
            "endpoint": cfg.get("feed", FEED)}
