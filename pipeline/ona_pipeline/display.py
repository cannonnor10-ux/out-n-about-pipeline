"""Human date and time strings, computed in the event's own time zone.

Used by the review screen and the static app build so times are rendered on the
server in the right zone (no browser time zone math, no UTC flash).
"""
from datetime import date, datetime
from zoneinfo import ZoneInfo

ZONE_SUFFIX = {"America/Phoenix": " (Arizona)", "America/Los_Angeles": " (Nevada)"}


def parse(s, tz):
    if not s:
        return None
    if len(s) == 10:
        return date.fromisoformat(s)
    return datetime.fromisoformat(s).astimezone(ZoneInfo(tz))


def _t(dt):
    return dt.strftime("%I:%M %p").lstrip("0")


def zone_label(dt, tz):
    return dt.tzname() + ZONE_SUFFIX.get(tz, "")


def when(ev):
    """Return dict: day ('Sat, Nov 7'), day_long ('Saturday, Nov 7'), time ('7:00 PM'),
    range ('7:00 PM to 9:00 PM MST'), zone ('MST'), short ('Sat, Nov 7 · 7:00 PM MST'), date_key."""
    tz = ev.get("timezone") or "America/Denver"
    s, e = parse(ev["start"], tz), parse(ev.get("end"), tz)
    d = s if isinstance(s, date) and not isinstance(s, datetime) else s.date()
    day = f"{d:%a}, {d:%b} {d.day}"
    day_long = f"{d:%A}, {d:%b} {d.day}"
    if ev.get("all_day") or not isinstance(s, datetime):
        ed = e if isinstance(e, date) and not isinstance(e, datetime) else (e.date() if e else None)
        rng = "All day" if not ed or ed == d else f"All day, through {ed:%a}, {ed:%b} {ed.day}"
        return {"day": day, "day_long": day_long, "time": "All day", "range": rng, "zone": "",
                "short": f"{day} · All day", "date_key": d.isoformat(), "hour": -1}
    z = zone_label(s, tz)
    if e and isinstance(e, datetime) and e > s:
        if e.date() == s.date():
            rng = f"{_t(s)} to {_t(e)} {z}"
        else:
            rng = f"{_t(s)} {z} to {e:%a}, {e:%b} {e.day}, {_t(e)}"
    else:
        rng = f"{_t(s)} {z}"
    return {"day": day, "day_long": day_long, "time": _t(s), "range": rng, "zone": z,
            "short": f"{day} · {_t(s)} {z}", "date_key": d.isoformat(), "hour": s.hour}
