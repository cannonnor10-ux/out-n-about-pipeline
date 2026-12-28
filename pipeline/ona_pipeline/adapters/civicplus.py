"""CivicPlus city calendars (Cedar City, Springdale, Kanab, Hurricane).

Discovers every calendar category from <base>/iCalendar.aspx, reads each
category's iCal feed and pulls the real event page (Calendar.aspx?EID=N) out of
the DESCRIPTION. If iCal discovery fails, falls back to the all-categories RSS
(<base>/RSSFeed.aspx?ModID=58&CID=All-calendar.xml), which only lists ~10 items.
"""
import html
import re
import time
from ..util import clean_text
from datetime import datetime
from zoneinfo import ZoneInfo

import feedparser

from .. import schema, util
from . import ical_common


TIME_PREFIX = re.compile(r"^\*?\s*\d{1,2}(:\d{2})?\s*([AP]\.?M\.?)?\s*(-|to)?\s*(\d{1,2}(:\d{2})?\s*[AP]\.?M\.?)?\s+(?=[A-Za-z])", re.I)


def discover(base):
    s = util.get(f"{base}/iCalendar.aspx").text
    cats = {}
    for m in re.finditer(r'href="[^"]*catID=(\d+)&(?:amp;)?feed=calendar"[^>]*>([^<]*)</a>', s):
        cats.setdefault(m.group(1), html.unescape(m.group(2)).strip())
    return cats


def fetch(cfg, ctx):
    base = cfg["base"]
    events, problems, raw = [], [], 0
    cats, last = {}, None
    for attempt in range(3):
        try:
            cats = discover(base)
            if cats:
                break
            last = RuntimeError("no calendar categories found")
        except Exception as ex:  # noqa: BLE001
            last = ex
            cats = {}
        time.sleep(2 * (attempt + 1))
    if not cats:
        problems.append(f"category discovery failed: {last}; using RSS")
        try:
            return _rss(cfg, problems)
        except Exception as rss_ex:  # noqa: BLE001
            # RSS is a short fallback; retry discovery once more before giving up so carry-over can run
            time.sleep(5)
            try:
                cats = discover(base)
            except Exception:  # noqa: BLE001
                cats = {}
            if not cats:
                raise rss_ex
    seen = {}
    for cid, cname in cats.items():
        if cid in cfg.get("skip_cat_ids", []):
            continue
        url = f"{base}/common/modules/iCalendar/iCalendar.aspx?catID={cid}&feed=calendar"
        try:
            label = [cname] if cname else []
            res = ical_common.fetch_ics(cfg["name"], url, default_town=cfg.get("default_town"),
                                        url_from="DESCRIPTION_EID", base_url=base, source_categories=label,
                                        window_days=cfg.get("window_days", 180))
        except Exception as ex:  # noqa: BLE001
            problems.append(f"catID {cid} ({cname}) failed: {ex}")
            continue
        raw += res["raw_count"]
        problems += res["problems"]
        for ev in res["events"]:
            k = (ev["url"], ev["start"])
            if k in seen:
                prev = seen[k]
                for c in ev["source_categories"]:
                    if c not in prev["source_categories"]:
                        prev["source_categories"].append(c)
                continue
            seen[k] = ev
            events.append(ev)
    # Springdale prefixes titles with the time ("*4PM-6PM Pickleball"); the time already lives in start/end
    for ev in events:
        stripped = TIME_PREFIX.sub("", ev["title"]).strip()
        if stripped and stripped != ev["title"]:
            ev["title"] = stripped
            if ev["free"] is None and schema.FREE_TEXT.search(stripped):
                ev["free"], ev["free_basis"] = True, "says free in title or description"
    # re-tag after categories from every calendar the event appears in are merged
    for ev in events:
        r = util.civic_reason(ev["title"], ev["source_categories"])
        ev["is_civic"], ev["civic_reason"], ev["hidden_by_default"] = bool(r), r, bool(r)
        if r:
            ev["category"] = "civic"
        elif ev["category"] == "civic":
            ev["category"] = util.categorize(ev["title"], ev["description"], ev["source_categories"])
    return {"events": events, "problems": problems, "raw_count": raw, "method": f"ical x{len(cats)} categories",
            "endpoint": f"{base}/iCalendar.aspx"}


def _rss(cfg, problems):
    base = cfg["base"]
    url = f"{base}/RSSFeed.aspx?ModID=58&CID=All-calendar.xml"
    f = feedparser.parse(util.get(url).content)
    events = []
    tz = ZoneInfo("America/Denver")
    for it in f.entries:
        dates = (it.get("calendarevent_eventdates") or "").strip()
        times = (it.get("calendarevent_eventtimes") or "").strip()
        loc = clean_text(it.get("calendarevent_location") or "").replace("\n", ", ").strip(" ,")
        try:
            d = datetime.strptime(dates.split(" - ")[0].strip(), "%B %d, %Y")
        except ValueError:
            problems.append(f"{it.get('link')}: unparsed date {dates!r}")
            continue
        start = end = None
        all_day = True
        m = re.match(r"(\d{1,2}:\d{2} [AP]M)\s*-\s*(\d{1,2}:\d{2} [AP]M)", times)
        if m:
            start = datetime.strptime(f"{d:%Y-%m-%d} {m.group(1)}", "%Y-%m-%d %I:%M %p").replace(tzinfo=tz)
            end = datetime.strptime(f"{d:%Y-%m-%d} {m.group(2)}", "%Y-%m-%d %I:%M %p").replace(tzinfo=tz)
            all_day = False
        else:
            start = d.date()
        ev, prob = schema.build(source=cfg["name"], source_event_id=it.get("link"), title=it.get("title"),
                                start=start, end=end, all_day=all_day, venue=loc.split(",")[0], address=loc,
                                url=it.get("link"), default_town=cfg.get("default_town"))
        (events.append(ev) if ev else problems.append(prob))
    return {"events": events, "problems": problems, "raw_count": len(f.entries), "method": "rss-fallback", "endpoint": url}
