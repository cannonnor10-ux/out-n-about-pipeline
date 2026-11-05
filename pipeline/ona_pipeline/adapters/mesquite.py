"""City of Mesquite, NV events (Webflow site, mesquitenv.gov).

No feed. Polite HTML scraper: the /events list gives each event's own page;
each page carries an AddEvent block with start, end, time zone
(America/Los_Angeles), title, description and location. About 15 pages, one
request per second.
"""
import html
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from .. import schema, util

BASE = "https://www.mesquitenv.gov"


def _span(page, cls):
    m = re.search(rf'<span class="{cls}">(.*?)</span>', page, re.S)
    return html.unescape(m.group(1)).strip() if m else ""


def fetch(cfg, ctx):
    lst = util.get(f"{BASE}/events").text
    links = sorted(set(re.findall(r'href="(/events/[a-z0-9-]+)"', lst)))
    events, problems = [], []
    fetched_at = util.iso(util.now_utc())
    for path in links[: cfg.get("max_pages", 40)]:
        url = BASE + path
        try:
            page = util.get(url).text
        except Exception as ex:  # noqa: BLE001
            problems.append(f"{path}: {ex}")
            continue
        tz = ZoneInfo(_span(page, "timezone") or "America/Los_Angeles")
        try:
            start = datetime.strptime(_span(page, "start"), "%b %d, %Y %I:%M %p").replace(tzinfo=tz)
        except ValueError:
            problems.append(f"{path}: no AddEvent start")
            continue
        try:
            end = datetime.strptime(_span(page, "end"), "%b %d, %Y %I:%M %p").replace(tzinfo=tz)
        except ValueError:
            end = None
        venue_m = re.search(r'<div class="u-psizes _3">([^<]+)</div><div class="u-psizes _3 full_add">([^<]*)</div>', page)
        venue = html.unescape(venue_m.group(1)).strip() if venue_m else ""
        addr = html.unescape(venue_m.group(2)).strip() if venue_m else _span(page, "location")
        ev, prob = schema.build(source=cfg["name"], source_event_id=path, title=_span(page, "title"),
                                start=start, end=end if end and end > start else None,
                                description=_span(page, "description"), venue=venue,
                                address=f"{addr}, Mesquite, NV" if "mesquite" not in addr.lower() else addr,
                                url=url, fetched_at=fetched_at, default_town="Mesquite")
        (events.append(ev) if ev else problems.append(f"{path}: {prob}"))
    return {"events": events, "problems": problems, "raw_count": len(links), "method": "html (event pages)",
            "endpoint": f"{BASE}/events"}
