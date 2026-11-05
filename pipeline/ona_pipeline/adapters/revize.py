"""City of St. George calendar (Revize CMS). Covers city events, St. George
Recreation, Art Museum, Community Arts (Electric Theater), Nature Center,
Thunder Junction and races.

Endpoint (the JSON the city's own calendar page loads):
  https://sgcityutah.gov/_assets_/plugins/revizeCalendar/calendar_data_handler.php
    ?webspace=stgeorge&relative_revize_url=//cms3.revize.com&protocol=https:
Items: title, start/end (local, no zone), url, location, desc (URL-encoded HTML),
calendar_displays (calendar ids), rrule (DTSTART/RDATE/RRULE text).
Only public-facing calendars are kept; league games, fitness classes, bus
service notices and public meetings are skipped.
"""
import re
from datetime import datetime, timedelta
from urllib.parse import unquote
from zoneinfo import ZoneInfo

from dateutil.rrule import rrulestr

from .. import schema, util

ENDPOINT = ("{base}/_assets_/plugins/revizeCalendar/calendar_data_handler.php"
            "?webspace=stgeorge&relative_revize_url=//cms3.revize.com&protocol=https:")
CALS = {"1": "Events", "2": "Parks & Trails", "12": "SunTran Bus Service", "17": "Public Meetings", "22": "Races",
        "23": "Youth Sports", "24": "Adult Sports", "25": "Community Arts", "26": "Aquatics", "28": "Art Museum",
        "30": "Pickleball", "31": "Registration", "35": "Thunder Junction", "38": "Nature Center",
        "39": "Softball", "40": "Aerobics"}
KEEP = {"1", "22", "25", "28", "35", "38"}
SKIP_TITLE = re.compile(r"registration (opens|closes)|season (begins|starts)|^no suntran", re.I)
TZ = ZoneInfo("America/Denver")


def _dt(s):
    return datetime.fromisoformat(s).replace(tzinfo=TZ) if s else None


def _dur(s):
    try:
        h, m = (int(x) for x in s.split(":")[:2])
        return timedelta(hours=h, minutes=m)
    except Exception:  # noqa: BLE001
        return None


def fetch(cfg, ctx):
    base = cfg.get("base", "https://sgcityutah.gov")
    url = ENDPOINT.format(base=base)
    items = util.get(url).json()
    now = util.now_utc()
    horizon = now + timedelta(days=cfg.get("window_days", 120))
    max_rep = cfg.get("max_per_series", 12)
    events, problems = [], []
    fetched_at = util.iso(now)
    for it in items:
        cals = [str(c) for c in it.get("calendar_displays") or []]
        if not set(cals) & KEEP or SKIP_TITLE.search(it.get("title") or ""):
            continue
        start = _dt(it.get("start"))
        if start is None:
            continue
        dur = (_dt(it.get("end")) - start) if it.get("end") else _dur(it.get("duration") or "")
        all_day = bool(it.get("allDay"))
        starts = [start]
        if it.get("rrule"):
            try:
                rule = rrulestr(it["rrule"].replace("\r", ""), forceset=True, ignoretz=True)
                starts = [d.replace(tzinfo=TZ) for d in rule.between(now.astimezone(TZ).replace(tzinfo=None) - timedelta(days=1),
                                                                     horizon.astimezone(TZ).replace(tzinfo=None), inc=True)][:max_rep]
            except Exception as ex:  # noqa: BLE001
                problems.append(f"{it.get('id')}: bad rrule {ex}")
                continue
        link = (it.get("url") or "").strip()
        if link and not link.startswith("http"):
            link = base + "/" + link.lstrip("/")
        url_kind = "event_page"
        if not link or "revize.com/revize/" in link:
            link, url_kind = f"{base}/calendar.php", "listing"
        desc = util.clean_text(unquote(it.get("desc") or ""))
        loc = util.clean_text(it.get("location") or "")
        for s in starts:
            if s + (dur or timedelta(0)) < now - timedelta(hours=1) or s > horizon:
                continue
            e = s + dur if dur and not all_day else None
            ev, prob = schema.build(source=cfg["name"], source_event_id=f"{it.get('id')}|{s:%Y%m%dT%H%M}",
                                    title=it.get("title"), start=s.date() if all_day else s,
                                    end=(e.date() if all_day and e else e), all_day=all_day,
                                    description=desc, venue=loc, address=loc,
                                    source_categories=[CALS.get(c, c) for c in cals], url=link, url_kind=url_kind,
                                    fetched_at=fetched_at, default_town="St. George")
            (events.append(ev) if ev else problems.append(f"{it.get('id')}: {prob}"))
    return {"events": events, "problems": problems, "raw_count": len(items), "method": "json", "endpoint": url}
