"""Washington City, UT community calendar (washingtonutah.gov, formerly washingtoncity.org).

No feed: the city renders its Google Calendar server-side, so this is a small
HTML scraper of the month view's day-by-day list (this month plus the next
cfg["months"] - 1). robots.txt allows all crawlers for search and reference
use (Content-Signal: search=yes, ai-train=no); nothing here trains a model.
Each item links to the city's page for that date (url_kind=listing). Items in
the orange "observance" color come from Google's US holidays calendar and are
skipped. Meetings and court sessions are tagged civic and hidden by default.
"""
import html
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from .. import schema, util

BASE = "https://washingtonutah.gov/tex/page.php?category=info&section=calendar"
DAY_RE = re.compile(r"<h4[^>]*>([A-Z][a-z]{2} \d{1,2}, \d{4})</h4>")
ITEM_RE = re.compile(r'<div style="padding-left: 40px; color: (#[0-9A-Fa-f]{6});[^"]*">\s*(.*?) : <a onclick="toggle_visibility\(\'(\d+)\'\)">(.*?)</a>'
                     r'.*?<div id="\3" style="display: none;">(.*?)</div></div></div>', re.S)
LOC_RE = re.compile(r'<a href="https://www\.google\.com/maps/place/([^"]*)"[^>]*>Location: (.*?) - \[Map\]</a>', re.S)
LINK_RE = re.compile(r'href="(https?://(?:www\.)?washington(?:city\.org|utah\.gov)/[^"]+)"', re.I)
TZ = ZoneInfo("America/Denver")
SKIP_COLORS = {"#FF6600"}
SKIP_TITLES = re.compile(r"^(justice court|utility payments due)\b", re.I)


def _t(s, d):
    s = s.strip().lower().replace(" ", "")
    m = re.match(r"(\d{1,2})(?::(\d{2}))?(am|pm)$", s)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3) == "pm" else 0)
    return datetime(d.year, d.month, d.day, h, int(m.group(2) or 0), tzinfo=TZ)


def _month_starts(n):
    today = util.now_utc().astimezone(TZ).date()
    y, m = today.year, today.month
    for _ in range(n):
        yield date(y, m, 1)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def fetch(cfg, ctx):
    events, problems, raw = [], [], 0
    fetched_at = util.iso(util.now_utc())
    seen = set()
    for first in _month_starts(cfg.get("months", 3)):
        url = f"{BASE}&date={first.month}/{first.day}/{first.year}"
        page = util.get(url).text
        # split the day-by-day list into (date, chunk)
        parts = DAY_RE.split(page)
        for i in range(1, len(parts) - 1, 2):
            try:
                d = datetime.strptime(parts[i], "%b %d, %Y").date()
            except ValueError:
                continue
            for color, when, iid, title, body in ITEM_RE.findall(parts[i + 1]):
                raw += 1
                title = util.clean_text(title)
                if iid in seen or color.upper() in SKIP_COLORS or SKIP_TITLES.search(title):
                    continue
                seen.add(iid)
                # Nov 4, 2026: the toggle id changes between page loads, so the id is built from date, time and title
                when = when.strip()
                if when.lower().startswith("all day"):
                    start, end, all_day = d, None, True
                else:
                    a, _, b = when.partition(" - ")
                    start, end, all_day = _t(a, d), (_t(b, d) if b else None), False
                    if start is None:
                        problems.append(f"{iid}: unparsed time {when!r}")
                        continue
                lm = LOC_RE.search(body)
                addr = html.unescape(lm.group(1)).strip() if lm else ""
                venue = util.clean_text(lm.group(2)) if lm else ""
                desc = LOC_RE.sub("", body)
                desc = re.sub(r"Facebook Event: Click Here", "", util.clean_text(desc)).strip()
                more = LINK_RE.search(body)
                ev, prob = schema.build(source=cfg["name"], source_event_id=f"{d.isoformat()}|{when}|{util.norm_title(title)}", title=title, start=start, end=end,
                                        all_day=all_day, description=desc, venue=venue,
                                        address=addr if "UT" in addr or "84780" in addr else f"{addr}, Washington, UT".strip(", "),
                                        url=f"{BASE}&page=datedetails&date={d.month:02d}/{d.day:02d}/{d.year}",
                                        url_kind="listing", external_url=more.group(1) if more else None,
                                        fetched_at=fetched_at, default_town="Washington City")
                (events.append(ev) if ev else problems.append(f"{iid}: {prob}"))
    return {"events": events, "problems": problems, "raw_count": raw, "method": "html (month list)", "endpoint": BASE}
