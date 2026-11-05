"""Simpleview CMS tourism sites (Visit Cedar City / Iron County).

Uses the same public JSON the site's own events page calls:
  <base>/plugins/core/get_simple_token/                    (short-lived token)
  <base>/includes/rest_v2/plugins_events_events_by_date/find/?json=<query>&token=<token>
Each item has its own page (<base>/event/<slug>/<recid>/), venue, city, lat/lon
and categories. Recurring items come back once per date in range (date field).
robots.txt asks for Crawl-delay: 2, which util.get honors.
"""
import json
from datetime import datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

from .. import schema, util

FIELDS = ["_id", "title", "url", "date", "startDate", "endDate", "startTime", "endTime", "location", "city",
          "state", "address1", "zip", "latitude", "longitude", "recid", "categories", "description",
          "admission", "linkUrl", "recurrence", "recurType"]


def fetch(cfg, ctx):
    base = cfg["base"]
    tz = ZoneInfo(cfg.get("tz", "America/Denver"))
    now = util.now_utc()
    # the API only accepts day boundaries (local midnight expressed in UTC); other times get a 403
    today = now.astimezone(tz).date()
    start = datetime.combine(today, datetime.min.time(), tz).astimezone(ZoneInfo("UTC"))
    end = datetime.combine(today + timedelta(days=cfg.get("window_days", 120)), datetime.min.time(), tz).astimezone(ZoneInfo("UTC"))
    token = util.get(f"{base}/plugins/core/get_simple_token/").text.strip()
    events, problems, raw, skip, limit = [], [], 0, 0, 50
    fetched_at = util.iso(now)
    while True:
        q = {"filter": {"active": True, "$and": [{"categories.catId": {"$exists": True}}],
                        "date_range": {"start": {"$date": start.strftime("%Y-%m-%dT%H:%M:%S.000Z")},
                                       "end": {"$date": end.strftime("%Y-%m-%dT%H:%M:%S.000Z")}}},
             "options": {"limit": limit, "skip": skip, "count": True, "castDocs": False,
                         "fields": {f: 1 for f in FIELDS}, "sort": {"date": 1, "rank": 1, "title_sort": 1}}}
        url = f"{base}/includes/rest_v2/plugins_events_events_by_date/find/?json={quote(json.dumps(q))}&token={token}"
        d = util.get(url).json()["docs"]
        docs = d.get("docs", [])
        for e in docs:
            raw += 1
            day = (e.get("date") or e.get("startDate") or "")[:10]
            try:
                local_day = datetime.fromisoformat((e.get("date") or e.get("startDate")).replace("Z", "+00:00")).astimezone(tz).date() \
                    if (e.get("date") or e.get("startDate")) else None
            except ValueError:
                local_day = None
            if local_day is None:
                problems.append(f"{e.get('recid')}: no date")
                continue
            st, et = e.get("startTime"), e.get("endTime")
            if st:
                s = datetime.combine(local_day, datetime.strptime(st[:5], "%H:%M").time(), tz)
                en = datetime.combine(local_day, datetime.strptime(et[:5], "%H:%M").time(), tz) if et else None
                if en and en <= s:
                    en = None
                all_day = False
            else:
                s, en, all_day = local_day, None, True
            loc = util.clean_text(e.get("location") or "")
            addr = ", ".join(x for x in (e.get("address1"), e.get("city"), e.get("state") or "UT", e.get("zip")) if x)
            cost = util.clean_text(e.get("admission") or "")
            ev, prob = schema.build(source=cfg["name"], source_event_id=f"{e.get('recid')}|{local_day}",
                                    title=e.get("title"), start=s, end=en, all_day=all_day,
                                    description=e.get("description") or "", venue=loc, address=addr,
                                    lat=e.get("latitude"), lon=e.get("longitude"),
                                    source_categories=[c.get("catName") for c in e.get("categories") or []],
                                    cost=cost, url=base + e["url"] if (e.get("url") or "").startswith("/") else e.get("url"),
                                    external_url=e.get("linkUrl") or None, fetched_at=fetched_at,
                                    default_town=cfg.get("default_town"))
            if ev and (e.get("location") or "").lower().startswith("virtual"):
                continue
            (events.append(ev) if ev else problems.append(f"{e.get('recid')}: {prob}"))
        skip += limit
        if not docs or skip >= d.get("count", 0) or skip > 2000:
            break
    # long-running exhibits come back once per day; keep at most N dates per item
    cap, seen, out = cfg.get("max_per_item", 6), {}, []
    for ev in events:
        k = ev["source_event_id"].split("|")[0]
        seen[k] = seen.get(k, 0) + 1
        if seen[k] <= cap:
            out.append(ev)
    return {"events": out, "problems": problems, "raw_count": raw, "method": "json (simpleview)",
            "endpoint": f"{base}/includes/rest_v2/plugins_events_events_by_date/find/"}
