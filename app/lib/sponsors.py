"""Site side of sponsor records. Renders nothing at all unless an approved, in-date, allowed record exists."""
import os
import sys
from html import escape as esc
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

sys.path.insert(0, "/workspace/ona/pipeline")
from ona_pipeline.sponsors import label, public_for_build  # noqa: E402,F401


def out_link(rec, where):
    u = urlsplit(rec["link"])
    q = dict(parse_qsl(u.query))
    q.setdefault("utm_source", "outnabout")
    q.setdefault("utm_medium", "referral")
    q.setdefault("utm_campaign", rec["id"])
    q.setdefault("utm_content", where)
    return urlunsplit((u.scheme, u.netloc, u.path, urlencode(q), u.fragment))


def _a(rec, where, inner, cls=""):
    return (f'<a class="{cls}" href="{esc(out_link(rec, where))}" target="_blank" rel="sponsored noopener" '
            f'data-cl="sponsor:{esc(rec["id"])}:{where}">{inner}</a>')


def _lab(rec):
    return f'<span class="splabel {esc(rec["kind"])}">{esc(label(rec))}</span>'


def presented_by(recs, place):
    r = [x for x in recs if f"presented_by:{place}" in x.get("placements", [])][:1]
    if not r:
        return ""
    r = r[0]
    return (f'<aside class="presented" data-sponsor="{esc(r["id"])}" aria-label="{esc(label(r))}">'
            f'<span class="small muted">Presented by</span> {_a(r, place, "<b>" + esc(r["name"]) + "</b>")} {_lab(r)}</aside>')


def event_pins(recs, evs, limit=2):
    """Featured pins sit in their own labeled row above the list. The list itself keeps its date order,
    so no free event is moved down or removed."""
    by = {e["id"]: e for e in evs}
    out = []
    for r in recs:
        for p in r.get("placements", []):
            if p.startswith("event_pin:") and p[10:] in by and len(out) < limit:
                out.append((r, by[p[10:]]))
    if not out:
        return ""
    cards = "".join(f'<a class="pin" href="{e["path"]}" data-sponsor="{esc(r["id"])}" data-cl="sponsor:{esc(r["id"])}:pin">'
                    f'{_lab(r)}<b>{esc(e["title"])}</b><span class="small muted">{esc(e["short"])} · {esc(e["place"])}</span></a>'
                    for r, e in out)
    return f'<div class="pins" aria-label="Featured events">{cards}</div>'


def plan_trip(recs, hike):
    r = [x for x in recs if "plan_trip" in x.get("placements", []) and (not x.get("towns") or hike.get("town") in x["towns"])][:3]
    if not r:
        return ""
    rows = "".join(f'<li>{_a(x, "plan_trip", "<b>" + esc(x["name"]) + "</b>")} {_lab(x)}'
                   f'{"<br><span class=small>" + esc(x["description"]) + "</span>" if x.get("description") else ""}</li>' for x in r)
    return (f'<div class="section" style="margin-left:0;margin-right:0"><h2>Plan your trip</h2></div>'
            f'<div class="plantrip" data-sponsor-box><ul>{rows}</ul><p class="small muted">Paid placements are labeled. They never change trail facts or rankings.</p></div>')
