"""Normalized event schema and the builder every adapter uses."""
import re
from datetime import date, datetime

from . import geo, util

FIELDS = ["id", "title", "description", "start", "end", "all_day", "timezone", "venue", "address",
          "town", "state", "lat", "lon", "category", "source_categories", "free", "cost", "url",
          "url_kind", "external_url", "source", "source_event_id", "fetched_at", "is_civic",
          "civic_reason", "hidden_by_default", "review_status", "also_listed_on"]


def build(source, source_event_id, title, start, end=None, all_day=False, description="",
          venue="", address="", town=None, lat=None, lon=None, source_categories=(), free=None,
          cost="", url=None, url_kind="event_page", external_url=None, fetched_at=None,
          default_town=None, location_texts=()):
    """Return (event_dict, problem). problem is a string when the item is unusable.

    start/end: aware datetimes (wall time already interpreted in the feed's zone)
    or datetime.date for all-day items. Nothing is guessed: missing values stay null.
    """
    title = util.clean_text(title)
    if not title:
        return None, "missing title"
    if start is None:
        return None, "missing start date"
    if not url or not str(url).startswith(("http://", "https://")) or util.is_redirect_wrapper(url):
        return None, f"missing or redirect url: {url!r}"

    t = town or geo.match_town(venue, address, *location_texts)
    town_source = "feed" if t else None
    if not t and default_town:
        t, town_source = default_town, "source default"
    tz = geo.town_tz(t) if t else geo.TZ_UT

    if isinstance(start, datetime):
        s = util.to_display(start, tz)
        e = util.to_display(end, tz) if isinstance(end, datetime) else None
        all_day = bool(all_day)
    else:
        s, e, all_day = start, end if isinstance(end, date) else None, True
    if all_day and isinstance(s, datetime):
        s = s.date()
        e = e.date() if isinstance(e, datetime) else e

    free_basis = "feed cost field" if free is not None else None
    if free is None and FREE_TEXT.search(title + " " + util.clean_text(description)[:400]):
        free, free_basis = True, "says free in title or description"
    reason = util.civic_reason(title, source_categories)
    ev = {
        "id": util.make_id(source, source_event_id or f"{url}|{s}"),
        "title": title,
        "description": util.clean_text(description, 700),
        "start": util.iso(s),
        "end": util.iso(e),
        "all_day": all_day,
        "timezone": tz,
        "venue": util.clean_text(venue) or None,
        "address": util.clean_text(address) or None,
        "town": t,
        "town_source": town_source,
        "state": geo.town_state(t) if t else None,
        "lat": _num(lat), "lon": _num(lon),
        "category": "civic" if reason else util.categorize(title, description, source_categories),
        "source_categories": [util.clean_text(c) for c in source_categories if c],
        "free": free,
        "free_basis": free_basis,
        "cost": util.clean_text(cost) or None,
        "url": url,
        "url_kind": url_kind,
        "external_url": external_url if external_url and not util.is_redirect_wrapper(external_url) else None,
        "source": source,
        "source_event_id": str(source_event_id) if source_event_id is not None else None,
        "fetched_at": fetched_at or util.iso(util.now_utc()),
        "is_civic": bool(reason),
        "civic_reason": reason,
        "hidden_by_default": bool(reason),
        "review_status": "pending",
        "also_listed_on": [],
        "_start_obj": s, "_end_obj": e, "_loc_text": " | ".join(x for x in (venue, address, *location_texts) if x),
    }
    return ev, None


FREE_TEXT = re.compile(r"(^free\b|\bfree (admission|entry|event|concert|show|to attend|for (all|everyone|the public))|"
                       r"\bfree and open to the public|\badmission is free|\bno cost\b|\bno charge\b)", re.I)


def _num(v):
    try:
        f = float(v)
        return f if f != 0 else None
    except (TypeError, ValueError):
        return None
