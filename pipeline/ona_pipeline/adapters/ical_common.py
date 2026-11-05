"""Generic iCal reader with recurrence expansion inside a rolling window."""
import re
from ..util import clean_text
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events

from .. import schema, util

EID_RE = re.compile(r"https?://\S+?calendar\.aspx\?EID=\d+", re.I)


def _aware(v, default_tz):
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=ZoneInfo(default_tz))
    return v


def fetch_ics(source, url, default_town=None, url_from="URL", base_url=None, window_days=180,
              source_categories=(), default_tz="America/Denver", listing_url=None, keep=None, max_per_uid=None):
    """listing_url: used (url_kind=listing) when an item has no URL of its own.
    keep(component, categories) -> bool drops items a source should not publish (room bookings...).
    max_per_uid caps how many dates of one repeating series are kept."""
    r = util.get(url)
    cal = icalendar.Calendar.from_ical(r.content)
    tz = str(cal.get("X-WR-TIMEZONE") or default_tz)
    now = util.now_utc()
    comps = recurring_ical_events.of(cal, skip_bad_series=True).between(now - timedelta(days=1), now + timedelta(days=window_days))
    events, problems = [], []
    fetched_at = util.iso(now)
    per_uid = {}
    for c in comps:
        title = str(c.get("SUMMARY") or "")
        ds, de = c.get("DTSTART"), c.get("DTEND")
        start = _aware(ds.dt, tz) if ds else None
        end = _aware(de.dt, tz) if de else None
        all_day = isinstance(start, date) and not isinstance(start, datetime)
        if all_day and isinstance(end, date) and end > start:
            end = end - timedelta(days=1)  # iCal DTEND is exclusive for all-day
        desc = str(c.get("DESCRIPTION") or "")
        ev_url = None
        if url_from == "URL" and c.get("URL"):
            ev_url = str(c.get("URL"))
        if url_from == "DESCRIPTION_EID" or not ev_url or "iCalendar.aspx" in (ev_url or ""):
            m = EID_RE.search(desc)
            ev_url = m.group(0) if m else None
            if m:
                desc = desc.replace(m.group(0), "").strip()
        if ev_url and ev_url.startswith("/") and base_url:
            ev_url = base_url + ev_url
        loc = clean_text(str(c.get("LOCATION") or "")).replace("\n", ", ").strip(" -,\t")
        uid = str(c.get("UID") or "")
        rid = c.get("RECURRENCE-ID")
        key = f"{uid}|{start}" if (rid or c.get("RRULE")) else uid or f"{title}|{start}"
        cats = list(source_categories)
        if c.get("CATEGORIES"):
            try:
                cats += [str(x) for x in c.get("CATEGORIES").cats]
            except Exception:  # noqa: BLE001
                pass
        if keep and not keep(c, cats):
            continue
        if max_per_uid:
            per_uid[uid] = per_uid.get(uid, 0) + 1
            if per_uid[uid] > max_per_uid:
                continue
        url_kind = "event_page"
        if not ev_url and listing_url:
            ev_url, url_kind = listing_url, "listing"
        geo_v = c.get("GEO")
        ev, prob = schema.build(source=source, source_event_id=key, title=title, start=start, end=end,
                                all_day=all_day, description=desc, venue=loc.split(",")[0] if loc else "",
                                address=loc, lat=getattr(geo_v, "latitude", None), lon=getattr(geo_v, "longitude", None),
                                source_categories=cats, url=ev_url, url_kind=url_kind, fetched_at=fetched_at,
                                default_town=default_town)
        (events.append(ev) if ev else problems.append(f"{uid}: {prob}"))
    return {"events": events, "problems": problems, "raw_count": len(comps), "endpoint": url}
