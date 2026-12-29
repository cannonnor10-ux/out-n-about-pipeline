"""Build the Out N About site (static, phone first, PWA).

    PY=/workspace/ona/pipeline/.venv/bin/python
    $PY scripts/make_demo_state.py                 # demo copy of the review state (real state untouched)
    $PY build.py --demo                            # demo build from demo-data/, "Demo data" flag on
    $PY build.py                                   # real approved events only, no demo flag
    $PY build.py --demo --site-url https://example.trycloudflare.com   # absolute links for OG and QR
    $PY build.py --public --site-url https://out-n-about-southern-utah.vercel.app
        # live site: auto-approved content from demo-data/, no demo banner or tags, no sample
        # businesses, robots allowed. This is what the weekly run deploys.

Dates and times are formatted here in each event's own time zone and written into the
HTML (no UTC flash). Nothing is invented: events come from approved feed events, trails
from /workspace/ona/data.json, and businesses are labeled samples.
"""
import argparse
import re
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import sponsors as SP
from lib import data as D  # noqa: E402
from lib import nws, pwa, shareimg  # noqa: E402
from lib import hikes as HK, hikepages as HP  # noqa: E402
from lib.ui import HANDLE, IG_URL, Site, appbar, backbar, empty_block, esc, ic, scene, scene_inline  # noqa: E402

NO_EVENTS = ("Fresh events are on the way", "We check local calendars every week and add new events automatically. "
             "Check back soon, or follow us on Instagram " + HANDLE + " for this week's picks.")
HOME_POINT = (37.0965, -113.5684)  # St. George


def short_time(d):
    return re.split(r"\s*[(,;]", d or "")[0].strip()


def save_payload(kind, item):
    if kind == "event":
        return {"k": "event:" + item["id"], "type": "event", "title": item["title"], "sub": item["short"] + " · " + item["place"],
                "url": item["path"], "date": item["date"], "cat": item["cat"], "scene": item["scene"], "ics": item["ics"],
                "src": item["url"]}
    if kind == "trail":
        return {"k": "trail:" + item["slug"], "type": "trail", "title": item["name"],
                "sub": f'{item["park"] or item["city"]} · {item["difficulty"]} · {item["miles"]} mi', "url": item["path"],
                "city": item["city"], "scene": "day"}
    return {"k": "biz:" + item["slug"], "type": "biz", "title": item["name"], "sub": f'{item["category"]} · {item["town"]} · Sample',
            "url": item["path"], "scene": "sage"}


def heart(kind, item, cls=""):
    p = esc(json.dumps(save_payload(kind, item)))
    name = item.get("title") or item.get("name")
    return f'<button class="heart {cls}" data-save="{p}" aria-label="Save {esc(name)}" aria-pressed="false">{ic("heart")}</button>'


def tags(e):
    t = ""
    if e["free"]:
        t += '<span class="tag free">Free</span>'
    if e["family"]:
        t += '<span class="tag fam">Family</span>'
    elif e["cat"] != "community":
        t += f'<span class="tag">{esc(e["cat_label"])}</span>'
    return t


def nws_block(key, snap, tz, place_label, lat, lon, compact=False, live=False):
    """Server-rendered snapshot; app.js refreshes it live from api.weather.gov when online."""
    fallback_url = f"https://forecast.weather.gov/MapClick.php?lat={lat}&lon={lon}"
    inner = ""
    if snap and snap.get("ok"):
        fetched = datetime.fromisoformat(snap["fetched_at"]).astimezone(D.ZoneInfo(tz))
        label = f"{fetched:%b} {fetched.day}, " + fetched.strftime("%I:%M %p").lstrip("0") + f" {fetched.tzname()}"
        alerts = snap.get("alerts") or []
        if alerts:
            inner += "".join(f'<div class="alert flood">{ic("alert")}<div><b>{esc(a["event"])}</b>{esc(a.get("headline") or "")}</div></div>' for a in alerts[:3])
        elif snap.get("alerts_ok"):
            inner += f'<div class="alert ok">{ic("check")}<div><b>No active NWS alerts</b>for {esc(place_label)}</div></div>'
        per = snap.get("periods") or []
        if per:
            rows = "".join(f'<div class="wxp"><b>{esc(p["name"])}</b><span>{p["temperature"]}°{p["temperatureUnit"]}</span><em>{esc(p["shortForecast"])}</em></div>' for p in per[: 2 if compact else 4])
            inner += f'<div class="wxrow">{rows}</div>'
        inner += f'<p class="wxsrc">National Weather Service · <span data-nws-label>Fetched {label}</span>{" · may be out of date" if snap.get("stale") else ""}</p>'
    elif live:
        inner = (f'<div class="alert ok">{ic("sun")}<div><b>Live forecast</b>Loading the National Weather Service forecast and alerts for this trailhead. '
                 f'Offline? Check <a href="{fallback_url}" target="_blank" rel="noopener">weather.gov</a> before you go, especially for flash floods in canyons.</div></div>')
    else:
        inner = (f'<div class="alert heat">{ic("alert")}<div><b>Weather info unavailable right now</b>Check '
                 f'<a href="{fallback_url}" target="_blank" rel="noopener">weather.gov</a> before you go, especially for flash floods in canyons.</div></div>')
    return (f'<section class="nws" data-nws="{lat},{lon}" data-tz="{tz}" data-place="{esc(place_label)}" data-fallback="{fallback_url}" '
            f'data-compact="{int(compact)}" aria-live="polite">{inner}</section>')


# ---------------------------------------------------------------- pages
ART = json.loads(open(os.path.join(HERE, "lib/desert.json")).read())


def event_photo(e, lazy=True):
    fallback = {"music": 0, "market": 1, "food-drink": 1, "theater-arts": 2,
                "outdoors": 3, "sports": 5}.get(e["cat"], 4)
    return (f'<img class="event-photo" data-photo-id="{esc(e["id"])}" '
            f'src="/assets/desert/{fallback}.webp" alt="" loading="{"lazy" if lazy else "eager"}">')


def home_row(e, i):
    free = " · Free" if e["free"] else ""
    when = e["short"]
    if e["weekend"] and e["time"] and e["tz"] == "America/Denver":
        when = e["day"].split(",")[0] + " · " + e["time"]
    return f'''<article class="fc r{i%3}" data-topic="{esc(e["cat"])}" data-place="{esc(e["town"])}">
<a href="{e["path"]}" class="story"><div class="frame">{event_photo(e,i>1)}</div>
<div class="copy"><small>{esc(when)}{free}</small><h3>{esc(e["title"])}</h3>
<span class="locale">{ic("pin","s16")}{esc(e["town"] or e["venue"] or "Southern Utah")}</span></div></a>
{heart("event", e)}<span class="seam">{ART["line"]}</span></article>'''


def desert_header(content):
    return f'''<div id="hero"><div class="skies" aria-hidden="true">
<img class="dayScene" src="/assets/desert/6.webp" alt=""><img class="nightScene" src="/assets/desert/7.webp" alt="">
<div id="birds">{ART["flock"]}</div>{ART["dunes"]}</div>
{appbar()}{content}</div>'''


def page_home(S, evs, wk, trails, home_nws, spons=()):
    fri, sun = wk
    label = f"{fri:%b} {fri.day} to {sun.day}" if fri.month == sun.month else f"{fri:%b} {fri.day} to {sun:%b} {sun.day}"
    wkev = [e for e in evs if e["weekend"]]
    feat_title, feat = ("This weekend", wkev) if wkev else ("Coming up", evs[:80])
    # Mix the first few picks to avoid a run of repeat performances.
    # Every date stays in the full chronological calendar.
    lead = []
    for category in ("music", "market", "theater-arts", "outdoors", "sports"):
        pick = next((e for e in feat if e["cat"] == category), None)
        if pick:
            lead.append(pick)
    featured = (lead + [e for e in feat if e not in lead])[:80]
    cards = ''.join(home_row(e, i) for i, e in enumerate(featured))
    areas = sorted(set(e['town'] for e in featured if e['town']))
    options = ''.join(f'<option>{esc(t)}</option>' for t in areas)
    categories = [('', 'All'), ('music', 'Music'), ('outdoors', 'Outdoors'), ('market', 'Markets'), ('theater-arts', 'Arts')]
    filters = ''.join(f'<button class="filter" data-pick="{c}" aria-pressed="{str(i == 0).lower()}">{ART["icons"][i]}<span>{name}</span>{ART["stroke"]}</button>' for i,(c,name) in enumerate(categories))
    near_sg = sorted([t for t in trails if HK.hav_mi((t["trailhead"]["lat"], t["trailhead"]["lon"]), HOME_POINT) < 30],
                     key=lambda t: (-t["quality"]["score"], t["name"]))
    tp = near_sg[0] if near_sg else (trails[0] if trails else None)
    trail = ""
    if tp:
        distance = f'{tp["miles"]} mi' + (" (est.)" if tp["distance"]["status"] == "estimated" else "")
        trail = f'''<section class="trailspot"><a href="{tp["path"]}">
<svg viewBox="0 0 400 36" preserveAspectRatio="none" aria-hidden="true"><path d="M0 0H400V7C295 42 257 -9 146 15Q65 38 0 17Z" fill="var(--paper)"/></svg>
<small>Trail pick</small><h2>{esc(tp["name"])}</h2>
<span>{esc(tp["place"] or tp["town"])} · {esc(tp["diff"])} · {distance}</span>
</a>{HP.heart(tp)}</section>'''
    main = f'''<section id="filters" aria-label="Categories">{filters}</section>
<div class="feat" id="picks">{cards}</div>
<button id="show-more" aria-controls="picks" aria-expanded="false" hidden><span>Show more</span>{ic("down","s16")}</button>
<div hidden id="no-picks">No matches here. Try another town or <a class="ink" href="/events.html">browse all events</a>.</div>
''' if evs else empty_block(*NO_EVENTS)
    when = label.replace(" to ", " – ") if wkev else "All dates"
    intro = f''' <div class="info"><h1>{feat_title}</h1><div class="meta">
<a href="/events.html{'#when=weekend' if wkev else ''}">{when} {ic('down','s16')}</a>
<span id="spark">{ART["point"]}</span>
<label><select aria-label="Town" id="area"><option value="">All towns</option>{options}</select>{ic('down','s16')}</label>
</div></div>'''
    body = f'''{desert_header(intro)}{SP.presented_by(spons, "home")}
{main}{trail}
<div class="homewx"><div class="forecastrow">{ART["icons"][0]}<a href="https://forecast.weather.gov/MapClick.php?lat={HOME_POINT[0]}&amp;lon={HOME_POINT[1]}" target="_blank" rel="noopener">St. George<small>Local forecast {ic("ext","s16")}</small></a></div>
{nws_block("home", home_nws, "America/Denver", "St. George", *HOME_POINT, compact=True)}</div>
<div class="more"><a href="/events.html">Events {ic("chev","s16")}</a><a href="/hikes.html">Hikes {ic("chev","s16")}</a><a href="/links.html">Local links {ic("chev","s16")}</a></div>'''
    return S.page("/", "Out N About Southern Utah", body, "Home", page_id="home")


def page_events(S, evs, today, spons=()):
    towns = sorted({e["town"] for e in evs if e["town"]})
    options = "".join(f"<option>{esc(t)}</option>" for t in towns)
    categories = sorted({(e["cat_label"], e["cat"]) for e in evs})
    types = "".join(f'<option value="{esc(c)}">{esc(label)}</option>' for label, c in categories)
    rows, last = "", None
    for e in evs:
        if e["date"] != last:
            rows += f'<div class="grp micro muted" data-group="{e["date"]}">{esc(e["day"])}</div>'
            last = e["date"]
        rows += f'''<a class="ev" href="{e["path"]}" data-id="{e["id"]}" data-date="{e["date"]}" data-etown="{esc(e["town"])}" data-cat="{e["cat"]}" data-free="{int(e["free"])}" data-family="{int(e["family"])}" data-q="{esc((e["title"] + " " + e["place"]).lower())}">
<div class="thumb">{scene(e["scene"])}{event_photo(e)}</div><div class="evb"><div class="small ink" style="font-weight:700">{esc(e["time"])}{(" " + esc(e["zone"])) if e["zone"] else ""}</div><h3>{esc(e["title"])}</h3><div class="small muted">{esc(e["town"] or e["place"])}</div><div class="row gap6 eventtags">{tags(e)}</div></div>{heart("event", e)}</a>'''
    listing = rows if evs else empty_block(*NO_EVENTS)
    sheet = f'''<div class="dim" id="dim" hidden></div>
<section class="sheet" id="sheet" role="dialog" aria-modal="true" aria-labelledby="s-title" hidden>
<div class="sheetbody">
<div class="grab"></div><div class="hero" id="s-hero"><button class="iconbtn glass" style="left:16px" data-close aria-label="Close">{ic("x")}</button><button class="iconbtn glass" style="right:16px" data-act="share" aria-label="Share">{ic("share")}</button><span class="tag" id="s-cat"></span></div>
<div class="sb"><a id="s-details" class="ink" href="#">Full event details {ic("chev","s16")}</a><h1 id="s-title" style="font-size:26px;line-height:30px"></h1><div class="row gap6" id="s-tags" style="margin-top:8px"></div>
<div class="kv">{ic("cal")}<div><b id="s-day"></b><span id="s-range"></span></div></div><div class="divider"></div>
<div class="kv">{ic("pin")}<div><b id="s-venue"></b><span id="s-town"></span></div></div>
<div class="acts"><button class="act" data-act="save">{ic("heart")}<span>Save</span></button><button class="act" data-act="ics">{ic("calplus")}Calendar</button><a class="act" data-act="dir" target="_blank" rel="noopener">{ic("nav")}Directions</a><button class="act" data-act="share">{ic("share")}Share</button></div>
<div class="about" id="s-about"><b>About</b><p id="s-desc"></p></div>
<div class="src"><div class="ok">{ic("check")}</div><div style="flex:1;font-size:13px;line-height:18px"><b style="font-size:14px" id="s-src"></b><br><span class="muted" id="s-fetched"></span></div><a class="row gap4 ink" style="font-weight:700;font-size:14px" id="s-orig" target="_blank" rel="noopener">Original {ic("ext", "s16")}</a></div>
</div></div><div class="sheetcta"><a class="btn primary block" id="s-cta">{ic("ig")} Share to Instagram</a></div></section>'''
    calendar = f'''<div class="calhead" id="calhead" hidden>
<div class="period"><button data-step="-1" aria-label="Previous day">{ic("back")}</button>
<h1><span id="period-name"></span><small id="period-sub"></small></h1>
<button data-step="1" aria-label="Next day">{ic("chev")}</button></div>
<div role="group" aria-label="Calendar view" class="modes">
<button data-view="day" aria-pressed="true">Day</button><button data-view="month" aria-pressed="false">Month</button></div></div>'''
    body = f'''{desert_header("")}{calendar}
<div id="plan" hidden>
<div id="calgrid" aria-label="Pick a date" hidden></div>
<div class="filters">
<label>{ic("pin","s16")}<select id="town" aria-label="Town"><option value="">All towns</option>{options}</select>{ic("down","s16")}</label>
<label><select id="type" aria-label="Event type"><option value="">All types</option>{types}</select>{ic("down","s16")}</label>
<label><input id="free" type="checkbox">Free</label></div>
<section id="findevents" hidden>
<label class="searchf">{ic("search")}<input id="q" type="search" placeholder="Search events, venues, towns" aria-label="Search events"><button id="endsearch" aria-label="Close search">{ic("x")}</button></label>
<div class="quick"><button data-when="weekend" aria-pressed="false">This weekend</button><button data-flag="family" aria-pressed="false">Family</button><a href="/map.html#events">Map {ic("map","s16")}</a></div></section>
<button id="cal-summary" hidden><strong></strong><span id="count" aria-live="polite"></span>{ic("chev","s16")}</button></div>
{SP.presented_by(spons, "events")}{SP.event_pins(spons, evs)}
<section id="daily"><div class="stamp" hidden></div>
<div id="list">{listing}</div></section>
<div id="nomatch" hidden><p></p><button id="next-date"></button><button id="clear-cal">Clear filters</button></div>
<div id="daylinks" hidden><button data-step="-1">{ic("back","s16")}<span></span></button><button data-step="1"><span></span>{ic("chev","s16")}</button></div>
{sheet}'''
    data = {"today": today.isoformat(), "events": {e["id"]: {k: e[k] for k in (
        "id", "title", "desc", "day_long", "range", "short", "venue", "town", "state", "place", "cat", "cat_label", "emoji", "scene",
        "free", "family", "url", "url_kind", "source", "fetched", "ics", "directions", "path", "date")} for e in evs}}
    return S.page("/events.html", "Events", body, "Events", page_id="events", data=data,
                  desc="What's happening across southern Utah this week: concerts, markets, festivals and family events.")


def page_event(S, e, img):
    share_url = S.abs(e["path"])
    imgs = ""
    if img:
        imgs = f'''<div class="section"><h2>Share it</h2></div><div class="shareimgs">
<figure><img src="{e["path"]}story.png" alt="Instagram story image for {esc(e["title"])}" loading="lazy" width="1080" height="1920"><figcaption>Story 1080 x 1920</figcaption><a class="btn outline" href="{e["path"]}story.png" download="{e["slug"]}-story.png">{ic("dl")} Download</a></figure>
<figure><img src="{e["path"]}post.png" alt="Instagram post image for {esc(e["title"])}" loading="lazy" width="1080" height="1350"><figcaption>Post 1080 x 1350</figcaption><a class="btn outline" href="{e["path"]}post.png" download="{e["slug"]}-post.png">{ic("dl")} Download</a></figure></div>'''
    sp = esc(json.dumps(save_payload("event", e)))
    body = f'''<div class="hero tall">{scene(e["scene"])}{event_photo(e,False)}{ART["dunes"]}{backbar(e["title"], share_url)}<span class="tag herotag">{e["emoji"]} {esc(e["cat_label"])}</span></div>
<main class="sb"><div data-photo-editor="{esc(e["id"])}" hidden></div><h1 style="font-size:26px;line-height:30px">{esc(e["title"])}</h1><div class="row gap6" style="margin-top:8px">{tags(e)}</div>
<div class="kv">{ic("cal")}<div><b>{esc(e["day_long"])}</b>{esc(e["range"])}</div></div><div class="divider"></div>
<div class="kv">{ic("pin")}<div><b>{esc(e["venue"] or e["town"] or "Location not given")}</b>{esc(", ".join(x for x in (e["town"], e["state"]) if x))}{'<span class="locapprox" style="display:block;color:#9a5b00;font-weight:600">Location approximate: the listing only gives the town, so it is not pinned on the map. Check the original listing for the exact spot.</span>' if e["loc_q"] in ("town_only", "none") else ''}</div></div>
<div class="acts"><button class="act" data-save="{sp}" aria-pressed="false">{ic("heart")}<span data-save-label>Save</span></button><button class="act" data-ics="{esc(json.dumps({"id": e["id"], "title": e["title"], "desc": e["desc"], "url": e["url"], "page": share_url, **e["ics"]}))}">{ic("calplus")}Calendar</button>
{f'<a class="act" href="{esc(e["directions"])}" target="_blank" rel="noopener">{ic("nav")}Directions</a>' if e["directions"] else ''}<button class="act" data-share-url="{share_url}" data-share-title="{esc(e["title"])}">{ic("share")}Share</button></div>
{f'<div class="about"><b>About</b><p>{esc(e["desc"])}</p></div>' if e["desc"] else ''}
<div class="src"><div class="ok">{ic("check")}</div><div style="flex:1;font-size:13px;line-height:18px"><b style="font-size:14px">From {esc(e["source"])}</b><br><span class="muted">Fetched {esc(e["fetched"])} · {('Added automatically. Spot something off? <a class="ink" href="' + IG_URL + '" target="_blank" rel="noopener">Let us know</a>.') if e.get("auto_demo") else "Demo approval" if S.demo else "Approved by Out N About"}{" · links to the source's event list" if e["url_kind"] == "listing" else ""}</span></div><a class="row gap4 ink" style="font-weight:700;font-size:14px" href="{esc(e["url"])}" target="_blank" rel="noopener">Original {ic("ext", "s16")}</a></div>
{imgs}<div style="height:16px"></div>
<div class="row gap8"><a class="btn outline" style="flex:1" href="/events.html">All events</a>{f'<button class="btn primary" style="flex:1.4" data-ig-share="{e["path"]}story.png" data-ig-name="{e["slug"]}-story.png">{ic("ig")} Instagram story</button>' if img else ''}</div></main>'''
    return S.page(e["path"], e["title"], body, "Events", page_id="event", og_image=e["path"] + "post.png" if img else "/assets/og-default.png",
                  desc=f'{e["short"]} · {e["place"]}. {e["desc"][:120]}'.strip(), og_type="article")


def page_trail(S, t, snap):
    share_url = S.abs(t["path"])
    stat = lambda v, k: f'<div class="stat"><b>{esc(str(v))}</b><span>{k}</span></div>'  # noqa: E731
    tiles = []
    tiles.append(("tree", "Shade", t["shade"] or "Not in our data yet", not t["shade"]))
    tiles.append(("park", "Parking", t["parking"] or "Not in our data yet", not t["parking"]))
    tiles.append(("ticket", "Fee", t["fee"] or "Not listed", False))
    tiles.append(("sun", "Best time", t["best_time"] or "Not listed", False))
    tiles.append(("drop", "Water", "Not in our data yet. Bring your own.", True))
    tiles.append(("signal", "Cell signal", "Not in our data yet", True))
    prep = "".join(f'<div class="prep">{ic(i)}<div><b>{k}{" <span class=newfield>new</span>" if new else ""}</b><span>{esc(v)}</span></div></div>' for i, k, v, new in tiles)
    items = t["bring"] + ["Check NWS alerts before you leave"]
    checklist = "".join(f'<label class="chk"><input type="checkbox" data-chk="{t["slug"]}" value="{i}"><span>{esc(x)}</span></label>' for i, x in enumerate(items))
    tg = []
    if t["kids"]:
        tg.append('<span class="tag fam">Kid friendly</span>')
    if t["dogs"]:
        tg.append('<span class="tag">Dogs OK</span>')
    elif t["dogs"] is False:
        tg.append('<span class="tag">No dogs</span>')
    if t["seasons"]:
        tg.append(f'<span class="tag">{" · ".join(s.capitalize() for s in t["seasons"])}</span>')
    if t["crowd"]:
        tg.append(f'<span class="tag">Crowds: {esc(t["crowd"])}</span>')
    if t["permit"]:
        tg.append('<span class="tag coral">Permit required</span>')
    sp = esc(json.dumps(save_payload("trail", t)))
    body = f'''<div class="hero tall">{scene("day")}{backbar(t["name"], share_url, None)}</div>
<main class="sb"><p class="micro" style="color:var(--sky-ink)">🥾 {esc(t["park"] or "Trail")} · {esc(t["city"])}</p><h1 style="margin-top:4px">{esc(t["name"])}</h1>
<div class="stats">{stat(t["difficulty"], "Difficulty")}{stat(f'{t["miles"]} mi', t["type"].capitalize() or "Distance")}{stat(f'{t["gain"]} ft', "Elev. gain")}{stat(short_time(t["duration"]) or "-", "Time")}</div>
{nws_block("trail", snap, t["tz"], t["park"] or t["city"], t["lat"], t["lon"])}
<div class="section" style="margin-left:0;margin-right:0"><h2>Trail prep</h2></div><div class="preps">{prep}</div>
<div class="section" style="margin-left:0;margin-right:0"><h2>Prep checklist</h2><span class="ink small" style="font-weight:700" data-chk-count="{t["slug"]}">0 of {len(items)} packed</span></div>
<div class="checklist">{checklist}</div>
{f'<div class="safety">{ic("alert")}<div><b>Safety</b>{esc(t["safety"])}</div></div>' if t["safety"] else ''}
<div class="section" style="margin-left:0;margin-right:0"><h2>About this trail</h2></div><p class="body">{esc(t["desc"])}</p>{f'<p class="body" style="margin-top:8px">{esc(t["highlights"])}</p>' if t["highlights"] else ''}
<div class="row gap6 wrap" style="margin-top:12px">{"".join(tg)}</div>
<div class="src" style="margin-top:14px"><div style="flex:1;font-size:13px;line-height:18px">Source: <b>{esc(t["source_name"] or "Not listed")}</b><br><span class="muted">Trail info comes from public sources. Check with the land manager before you go.</span></div>{f'<a class="row gap4 ink" style="font-weight:700;font-size:14px" href="{esc(t["source_url"])}" target="_blank" rel="noopener">Source page {ic("ext", "s16")}</a>' if t["source_url"] else ''}</div>
<div class="row gap8" style="margin-top:16px"><button class="btn outline" style="flex:1" data-save="{sp}" aria-pressed="false">{ic("heart")}<span data-save-label>Save</span></button><a class="btn primary" style="flex:1.3" href="{t["directions"]}" target="_blank" rel="noopener">{ic("nav")} Directions</a></div>
<button class="btn outline block" style="margin-top:10px" data-share-url="{share_url}" data-share-title="{esc(t["name"])}">{ic("share")} Share this trail</button></main>'''
    return S.page(t["path"], t["name"], body, "Map", page_id="trail",
                  desc=f'{t["difficulty"]} · {t["miles"]} mi · {t["gain"]} ft gain. {t["desc"][:140]}', og_type="article")


def page_biz(S, b):
    share_url = S.abs(b["path"])
    sp = esc(json.dumps(save_payload("biz", b)))
    body = f'''<div class="hero tall">{scene("sage")}{backbar(b["name"], share_url)}<span class="tag herotag samplechip">Sample listing</span></div>
<main class="sb"><p class="micro" style="color:var(--sky-ink)">{b["emoji"]} {esc(b["category"])} · {esc(b["town"])}</p><h1 style="margin-top:4px">{esc(b["name"])}</h1>
<div class="samplenote">{ic("alert")}<div><b>This is a sample business.</b> It shows how a partner listing will look. It is not a real place, and the perk is not real.</div></div>
<div class="perk big">{ic("tag")} {esc(b["perk"])}</div>
<div class="kv">{ic("clock")}<div><b>Hours</b>{esc(b["hours"])}</div></div><div class="divider"></div>
<div class="kv">{ic("pin")}<div><b>{esc(b["town"])}, UT</b>Sample pin near the town center, no real address</div></div>
<p class="body" style="margin-top:8px">{esc(b["blurb"])}</p>
<div class="row gap8" style="margin-top:16px"><button class="btn outline" style="flex:1" data-save="{sp}" aria-pressed="false">{ic("heart")}<span data-save-label>Save</span></button><button class="btn primary" style="flex:1" data-share-url="{share_url}" data-share-title="{esc(b["name"])}">{ic("share")} Share</button></div></main>'''
    return S.page(b["path"], b["name"] + " (sample)", body, "Local", page_id="biz", desc=f'Sample listing. {b["perk"]}.', noindex=True)


def page_map(S, trails, evs, bizs):
    md = {"hikes": [{"k": t["slug"], "name": t["name"], "lat": round(t["trailhead"]["lat"], 5), "lon": round(t["trailhead"]["lon"], 5),
                     "sub": (t["place"] + " · " if t["place"] else "Near ") + t["town"], "diff": t["diff"].lower(), "difficulty": t["diff"], "miles": t["miles"],
                     "est": t["distance"]["status"] == "estimated", "gain": (t["climb"] or {}).get("value"),
                     "gainest": (t["climb"] or {}).get("status") == "estimated", "dogs": t["dogs_ok"], "url": t["path"], "dir": t["dir_google"],
                     "save": HP.save_payload(t)} for t in trails],
          "events": [{"k": e["id"], "name": e["title"], "lat": e["lat"], "lon": e["lon"], "sub": e["place"], "venue": e.get("venue") or "",
                      "when": e["short"], "day": e["day"], "time": e["time"], "hour": e.get("hour"),
                      "date": e["date"], "weekend": e["weekend"], "free": e["free"], "cat": e["cat_label"], "url": e["path"],
                      "dir": e["directions"], "save": save_payload("event", e)} for e in evs if e["lat"] and e["lon"]],
          "events_unpinned": sum(1 for e in evs if not (e["lat"] and e["lon"])),
          "events_approx": [{"k": e["id"], "name": e["title"], "alat": e["approx_lat"], "alon": e["approx_lon"], "town": e["town"],
                             "sub": e["place"], "when": e["short"], "date": e["date"], "weekend": e["weekend"], "free": e["free"],
                             "cat": e["cat_label"], "url": e["path"]} for e in evs if not (e["lat"] and e["lon"]) and e.get("approx_lat")],
          "biz": [{"k": b["slug"], "name": b["name"], "lat": b["lat"], "lon": b["lon"], "sub": f'{b["category"]} · {b["town"]} · Sample',
                   "cat": b["category"], "perk": b["perk"], "url": b["path"], "save": save_payload("biz", b)} for b in bizs]}
    body = f'''<div class="mapwrap"><div id="map" aria-label="Map of hikes, events and businesses"></div>
<div class="mapui"><label class="searchf map">{ic("search")}<input id="mq" type="search" placeholder="Search hikes, events, places" aria-label="Search the map"></label>
<div class="seg" role="tablist"><button role="tab" data-mode="hikes" class="on">🥾 Hikes</button><button role="tab" data-mode="events">📅 Events</button>{'<button role="tab" data-mode="biz">🏪 Businesses</button>' if bizs else ''}</div>
<div class="chips" id="mchips"></div></div>
<div class="mapbtns"><button class="iconbtn glass" id="locate" aria-label="Show my location">{ic("locate")}</button></div>
<div class="tilenote">Zoom in for trail lines</div>
<div class="peek" id="peek" hidden></div><div class="mapcount" id="mcount"></div></div>'''
    head = '<link rel="stylesheet" href="/assets/vendor/leaflet/leaflet.css"><link rel="stylesheet" href="/assets/vendor/leaflet/MarkerCluster.css">'
    return S.page("/map.html", "Map", body, "Map", page_id="map", data=md, extra_head=head,
                  scripts=("/assets/vendor/leaflet/leaflet.js", "/assets/vendor/leaflet/leaflet.markercluster.js", "/assets/vendor/protomaps/protomaps-leaflet.js", "/assets/tiles.js", "/assets/map.js"),
                  desc="Map of hikes, events and local spots across southern Utah.")


def page_saved(S):
    body = f'''<div class="top"><div class="row between"><h1>Saved</h1><a class="iconbtn" href="/events.html" aria-label="Find more">{ic("plus")}</a></div></div>
<div class="syncnote">{ic("heart")}<div><b>Saved to your account.</b> <button class="ink" data-account>Manage account</button></div></div>
<div class="section"><h2>Your badges</h2><span class="small muted" id="badgecount"></span></div><div class="badges" id="badges"></div>
<div class="segtabs" role="tablist"><button data-list="want" class="on">Want to do <i data-n="want">0</i></button><button data-list="weekend">This weekend <i data-n="weekend">0</i></button><button data-list="done">Done <i data-n="done">0</i></button></div>
<p class="small muted" style="text-align:center;margin:8px 20px 0">Move items between lists. Mark them done to earn badges.</p>
<div id="savedlist" class="savedlist"></div>
<div id="savedempty" hidden>{empty_block("Nothing here yet", "Tap the heart on any event or hike and it will wait for you here, even after you close the app.", ("Browse events", "/events.html"))}</div>'''
    gate = '<div class="empty" data-gate><h1>Sign in to save content</h1><button data-account class="btn primary">Sign in</button></div>'
    return S.page("/saved.html", "Saved", gate + '<main data-member hidden>' + body + '</main>', "Saved", page_id="saved", noindex=True)


def page_local(S, bizs, note):
    cats = sorted({b["category"] for b in bizs})
    emo = {b["category"]: b["emoji"] for b in bizs}
    sp = next((b for b in bizs if b.get("sponsored")), None)
    spon = ""
    if sp:
        spon = f'''<a class="card spon" href="{sp["path"]}"><div class="img">{scene("dusk")}<span class="tag sponsored">Sponsored partner · Sample</span></div>
<div class="body"><h2 style="color:#fff">{esc(sp["name"])}</h2><div class="small" style="color:#cfe0f1">{esc(sp["category"])} · {esc(sp["town"])} · {esc(sp["hours"])}</div>
<div class="perkbtn">{ic("tag")} {esc(sp["perk"])}</div></div></a>'''
    rows = "".join(f'''<div class="biz" data-bcat="{esc(b["category"])}" data-q="{esc((b["name"] + " " + b["category"] + " " + b["town"]).lower())}"><a class="bizmain" href="{b["path"]}"><div class="bizicon">{b["emoji"]}</div><div style="flex:1;min-width:0"><h3>{esc(b["name"])}</h3><div class="small muted">{esc(b["category"])} · {esc(b["town"])} · <b class="samplechip">Sample</b></div>
<div class="perk">{ic("tag", "s16")} {esc(b["perk"])}</div></div></a>{heart("biz", b)}</div>''' for b in bizs if not b.get("sponsored"))
    chips = '<button class="chip on" data-bc="">All</button>' + "".join(f'<button class="chip" data-bc="{esc(c)}">{emo[c]} {esc(c)}</button>' for c in cats)
    body = f'''<div class="top"><div class="row between"><div><h1>Local</h1><p class="small muted">Shop, eat and play local. Perks for Out N About fans 🧡</p></div><a class="iconbtn" href="/map.html#biz" aria-label="Businesses map">{ic("map")}</a></div>
<div class="samplenote" style="margin-top:12px">{ic("alert")}<div><b>Sample businesses.</b> {esc(note.split(". ")[1] if ". " in note else note)}. Real partner listings come later.</div></div>
<label class="searchf">{ic("search")}<input id="lq" type="search" placeholder="Search local spots" aria-label="Search local spots"></label></div>
<div class="fl"><div class="chips">{chips}</div></div><div style="padding:12px 20px 0">{spon}</div>
<div class="section"><h2>Near you</h2><span class="small muted">Sample list</span></div><div id="bizlist">{rows}</div>'''
    return S.page("/local.html", "Local", body, "Local", page_id="local", desc="Sample local businesses and perks.", noindex=True)


def page_links(S, evs, qr_svg):
    first = next((e for e in evs if e["weekend"]), evs[0] if evs else None)
    feat = f'<a class="lib feat" data-cl="bio:featured" href="{first["path"]}"><em>📍</em><span>Featured: {esc(first["title"])}</span><b class="new">NEW</b></a>' if first else ""
    body = f'''<main class="bio"><img class="biologo" src="/assets/logo-circle.png" alt="Out N About logo" width="120" height="120">
<h1>Out N About Southern Utah</h1><p class="muted">Your family guide to what's happening in southern Utah ☀️ Events, hikes and local finds, fresh every week.</p>
<a class="chip" style="margin:12px auto 0" href="{IG_URL}" target="_blank" rel="noopener">{ic("ig", "s16")} {HANDLE}</a>
<div class="libs">{feat}<a class="lib" data-cl="bio:weekend" href="/events.html#when=weekend"><em>📅</em><span>This weekend's events</span>{ic("chev")}</a>
<a class="lib" data-cl="bio:hikes" href="/hikes.html"><em>🥾</em><span>Find a hike near you</span>{ic("chev")}</a>
{'' if S.public else f'<a class="lib" data-cl="bio:local" href="/local.html"><em>🧡</em><span>Local perks and deals (sample)</span>{ic("chev")}</a>'}
<div class="lib off"><em>➕</em><span>Submit your event</span><b class="soon">Soon</b></div></div>
<div class="emailbox"><b>💌 Weekend picks every Thursday</b><p class="small muted">Email signup is coming soon.</p></div>
<div class="qrbox"><div class="qr" role="img" aria-label="QR code for {esc(S.url)}">{qr_svg}</div><div><b>Scan to open on your phone</b><p class="small muted">Opens {esc(S.url)}</p></div></div>
<p class="small muted" style="text-align:center;margin-top:16px"><a href="/">Open the full site</a></p></main>'''
    return S.page("/links.html", "Links", body, None, page_id="links", desc="Out N About Southern Utah links: events, hikes and local perks.")


def page_trails(S, trails):
    by = {}
    for t in trails:
        by.setdefault(t["city"], []).append(t)
    rows = ""
    for city in sorted(by):
        rows += f'<div class="grp micro muted">{esc(city)}</div>'
        rows += "".join(f'<a class="ev" href="{t["path"]}"><div class="thumb">{scene("day")}</div><div class="evb"><h3>{esc(t["name"])}</h3><div class="small muted">{esc(t["park"])} · {esc(t["difficulty"])} · {t["miles"]} mi</div></div>{heart("trail", t)}</a>' for t in by[city])
    body = f'<div class="top"><div class="row between"><h1>Hikes</h1><a class="iconbtn" href="/map.html#hikes" aria-label="Hikes map">{ic("map")}</a></div><p class="small muted">{len(trails)} trails in our area. Trail info comes from public sources. Check conditions before you go.</p></div>{rows}'
    return S.page("/trails.html", "Hikes", body, "Map", page_id="trails")


def page_offline(S):
    body = f'{appbar()}' + empty_block("You're offline", "This page isn't saved on your phone yet. Try again when you’re connected.", ("Home", "/"), emo="📵")
    return S.page("/offline.html", "Offline", body, "Home", page_id="offline", noindex=True)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help='use demo-data and show the "Demo data" flag')
    ap.add_argument("--public", action="store_true",
                    help="live site: content from demo-data (auto-approve), no demo UI, no sample businesses, indexable")
    ap.add_argument("--events", help="events_public.json to read")
    ap.add_argument("--hikes", help="hikes_public.json to read")
    ap.add_argument("--site-url", default=os.environ.get("ONA_SITE_URL", "http://localhost:8090"))
    ap.add_argument("--out", default=os.path.join(HERE, "dist"))
    ap.add_argument("--sponsors", help="sponsors_public.json to read (missing file means no sponsor slots)")
    ap.add_argument("--skip-images", action="store_true")
    ap.add_argument("--skip-nws", action="store_true")
    a = ap.parse_args()
    content_demo = a.demo or a.public   # auto-approved copy of the review state lives in demo-data/
    ui_demo = a.demo and not a.public   # demo banner, DEMO DATA tags, noindex
    events_path = a.events or (os.path.join(HERE, "demo-data/events_public.json") if content_demo else "/workspace/ona/pipeline/data/events_public.json")
    now = datetime.now(D.DEN)
    S = Site(a.site_url, ui_demo, f"{now:%b %d %I:%M %p %Z}", public=a.public)
    evs, wk = D.load_events(events_path, now)
    hikes_path = a.hikes or (os.path.join(HERE, "demo-data/hikes/hikes_public.json") if content_demo else "/workspace/ona/pipeline/hikes/data/hikes_public.json")
    old_trails, dropped = D.load_trails()
    trails, attribution = HK.load(hikes_path) if os.path.exists(hikes_path) else ([], {})
    camp_path = os.path.join(os.path.dirname(hikes_path), "camping.json")
    camping = json.load(open(camp_path)) if os.path.exists(camp_path) else None
    sp_path = a.sponsors or (os.path.join(HERE, "demo-data/sponsors/sponsors_public.json") if content_demo else "/workspace/ona/pipeline/data/sponsors/sponsors_public.json")
    spons = SP.public_for_build(sp_path, now.date())
    bizs, bnote = D.load_businesses(os.path.join(HERE, "sample-data/businesses.json"))
    if a.public:  # sample businesses are not real places; never ship them on the live site
        bizs = []
    snaps = {} if a.skip_nws else nws.many([HOME_POINT])  # hike pages load NWS live in the browser
    key = lambda la, lo: f"{la:.4f},{lo:.4f}"  # noqa: E731

    if os.path.exists(a.out):
        shutil.rmtree(a.out)
    shutil.copytree(os.path.join(HERE, "src", "assets"), os.path.join(a.out, "assets"))
    W = lambda p, s: (os.makedirs(os.path.dirname(os.path.join(a.out, p.lstrip("/"))), exist_ok=True),  # noqa: E731
                      open(os.path.join(a.out, p.lstrip("/")), "w").write(s))
    imgs = {} if a.skip_images else shareimg.render(evs, a.out, demo=ui_demo, wk=wk)
    tiles_src = os.environ.get("ONA_TILES", "/workspace/ona/tiles/region-z13.pmtiles")
    if os.path.exists(tiles_src):
        os.makedirs(os.path.join(a.out, "tiles"), exist_ok=True)
        shutil.copy(tiles_src, os.path.join(a.out, "tiles", "region.pmtiles"))
    W("/index.html", page_home(S, evs, wk, trails, snaps.get(key(*HOME_POINT)), spons))
    W("/events.html", page_events(S, evs, now.date(), spons))
    for e in evs:
        W(e["path"] + "index.html", page_event(S, e, imgs.get(e["id"])))
    for t in trails:
        W(t["path"] + "index.html", HP.page_hike(S, t, evs, nws_block, attribution, camping, SP.plan_trip(spons, t)))
        W(t["path"] + "route.gpx", HK.gpx(t, S.url))
        W(t["path"] + "thumb.svg", HK.route_svg(t, 120, 90).replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1))
        if not a.skip_images:
            HK.share_png(t, os.path.join(a.out, t["path"].lstrip("/"), "share.png"), ui_demo)
    W("/hikes.html", HP.page_hikes(S, trails, SP.presented_by(spons, "hikes")))
    W("/assets/hikes-index.json", json.dumps([HP.index_item(t) for t in trails], separators=(",", ":")))
    W("/assets/hike-lines.json", json.dumps(HP.lines_file(trails), separators=(",", ":")))
    # old /t/ trail pages now point at the matching hike, or the hike list
    by_legacy = {t["legacy"]["id"]: t["path"] for t in trails if t.get("legacy")}
    redirects = 0
    for o in old_trails:
        dest = by_legacy.get(o["id"], "/hikes.html")
        W(o["path"] + "index.html", f'<!doctype html><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="{S.abs(dest)}"><meta http-equiv="refresh" content="0; url={dest}"><a href="{dest}">This trail page moved</a>')
        redirects += 1
    for b in bizs:
        W(b["path"] + "index.html", page_biz(S, b))
    W("/map.html", page_map(S, trails, evs, bizs))
    W("/trails.html", '<!doctype html><meta charset="utf-8"><title>Hikes</title><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=/hikes.html"><a href="/hikes.html">Hikes</a>')
    W("/saved.html", page_saved(S))
    if a.public:
        W("/local.html", '<!doctype html><meta charset="utf-8"><title>Out N About</title><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=/"><a href="/">Home</a>')
    else:
        W("/local.html", page_local(S, bizs, bnote))
    W("/links.html", page_links(S, evs, pwa.qr_svg(S.url + "/")))
    W("/offline.html", page_offline(S))
    pages = ["/", "/events.html", "/map.html", "/hikes.html"] + ([] if a.public else ["/local.html"]) + ["/links.html"] + \
            [e["path"] for e in evs] + [t["path"] for t in trails]
    pwa.write_all(a.out, S, pages, demo=ui_demo)
    report = {"built_at": now.isoformat(timespec="seconds"), "site_url": S.url, "demo": ui_demo, "public": a.public, "events_file": events_path,
              "events": len(evs), "events_with_coords": sum(1 for e in evs if e["lat"]), "hikes": len(trails), "hikes_file": hikes_path, "old_trail_redirects": redirects,
              "hikes_matched_to_old_trails": len(by_legacy), "trails_dropped": dropped, "businesses_sample": len(bizs), "share_images": len(imgs) * 2,
              "sponsors_file": sp_path, "sponsors_live": [r["id"] for r in spons], "nws_points": len(snaps), "nws_ok": sum(1 for s in snaps.values() if s.get("ok"))}
    json.dump(report, open(os.path.join(a.out, "build-report.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "trails_dropped"}), f"dropped trails: {len(dropped)}")


if __name__ == "__main__":
    main()
