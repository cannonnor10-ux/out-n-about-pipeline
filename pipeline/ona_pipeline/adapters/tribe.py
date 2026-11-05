"""The Events Calendar (Tribe) WordPress REST API adapter, with iCal fallback.

Used by Greater Zion (events.greaterzion.com), Tuacahn and Utah State Parks.
JSON endpoint: <base>/wp-json/tribe/events/v1/events
iCal fallback: <base>/events/?ical=1 (only the current list view, so fewer items)
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .. import schema, util
from . import ical_common


def _zone(tz):
    """IANA name, or a WordPress manual offset like "UTC-7" (Santa Clara)."""
    import re
    from datetime import timezone as _tz
    m = re.fullmatch(r"UTC([+-]\d{1,2})(?:[:.](\d{2}))?", tz or "")
    if m:
        h = int(m.group(1))
        return _tz(timedelta(hours=h, minutes=(int(m.group(2) or 0)) * (1 if h >= 0 else -1)))
    return ZoneInfo(tz or "America/Denver")


def _parse_local(s, tz):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=_zone(tz))


def _free(e):
    cost = (e.get("cost") or "").strip()
    vals = (e.get("cost_details") or {}).get("values") or []
    if cost.lower() == "free" or (vals and all(str(v) in ("0", "0.00") for v in vals)):
        return True
    if vals and any(str(v) not in ("0", "0.00") for v in vals):
        return False
    return None


def fetch(cfg, ctx):
    base = cfg["base"]
    today = util.now_utc().astimezone(ZoneInfo("America/Denver")).date()
    horizon = today + timedelta(days=cfg.get("horizon_days", 365))
    url = (f"{base}/wp-json/tribe/events/v1/events?per_page=50&status=publish"
           f"&start_date={today} 00:00:00&end_date={horizon} 23:59:59")
    events, problems, raw_count = [], [], 0
    fetched_at = util.iso(util.now_utc())
    try:
        page = 1
        while url and page <= cfg.get("max_pages", 40):
            d = util.get(url).json()
            for e in d.get("events", []):
                raw_count += 1
                v = e.get("venue") or {}
                if isinstance(v, list):
                    v = v[0] if v else {}
                tz = e.get("timezone") or "America/Denver"
                all_day = str(e.get("all_day")).lower() == "true" or e.get("all_day") is True
                start = _parse_local(e["start_date"], tz)
                end = _parse_local(e["end_date"], tz) if e.get("end_date") else None
                if all_day:
                    start, end = start.date(), end.date() if end else None
                addr = ", ".join(x for x in (v.get("address"), v.get("city"), v.get("stateprovince") or v.get("state"), v.get("zip")) if x)
                ev, prob = schema.build(
                    source=cfg["name"], source_event_id=e.get("id"), title=e.get("title"),
                    start=start, end=end, all_day=all_day, description=e.get("description"),
                    venue=v.get("venue") or "", address=addr, lat=v.get("geo_lat"), lon=v.get("geo_lng"),
                    source_categories=[c.get("name") for c in e.get("categories") or []],
                    free=_free(e), cost=e.get("cost"), url=e.get("url"),
                    external_url=e.get("website") or None, fetched_at=fetched_at,
                    default_town=cfg.get("default_town"),
                    location_texts=[e.get("title") or ""] if cfg.get("title_as_location") else [])
                (events.append(ev) if ev else problems.append(f"{e.get('id')}: {prob}"))
            url = d.get("next_rest_url")
            page += 1
        return {"events": events, "problems": problems, "raw_count": raw_count, "method": "json", "endpoint": base + "/wp-json/tribe/events/v1/events"}
    except Exception as ex:  # noqa: BLE001
        ctx["log"](f"[{cfg['name']}] JSON failed ({ex}); trying iCal fallback")
        res = ical_common.fetch_ics(cfg["name"], f"{base}/events/?ical=1", default_town=cfg.get("default_town"),
                                    url_from="URL")
        res["method"] = "ical-fallback"
        res["problems"].insert(0, f"JSON endpoint failed: {ex}")
        return res
