"""Hike list, hike detail and the hikes data files for the map."""
import json
from datetime import datetime

from . import hikes as HK
from .ui import IG_URL, esc, ic, scene

DIFF_ORDER = {"Easy": 0, "Moderate": 1, "Hard": 2, "Not rated": 3}


def save_payload(h):
    return {"k": "hike:" + h["slug"], "type": "trail", "title": h["name"], "sub": f'{h["place"] or "Near " + h["town"]} · {h["diff"]} · {h["miles"]} mi',
            "url": h["path"], "city": h["town"], "scene": "day"}


def heart(h, cls=""):
    return (f'<button class="heart {cls}" data-save="{esc(json.dumps(save_payload(h)))}" aria-label="Save {esc(h["name"])}" '
            f'aria-pressed="false">{ic("heart")}</button>')


def climb_txt(h):
    c = h["climb"]
    return f'{c["value"]:,} ft' if c else "-"


def index_item(h):
    return {"k": h["slug"], "n": h["name"], "p": h["place"], "t": h["town"], "s": h["state"], "d": h["diff"],
            "ds": (h["difficulty"] or {}).get("status"), "m": h["miles"], "mk": h["distance"]["status"],
            "c": (h["climb"] or {}).get("value"), "dog": h["dogs_ok"], "se": h["seasons"], "tg": h["tags"],
            "lat": round(h["trailhead"]["lat"], 5), "lon": round(h["trailhead"]["lon"], 5), "u": h["path"], "q": h["quality"]["score"],
            "sv": save_payload(h)}


def row(h):
    est = h["distance"]["status"] == "estimated"
    return (f'<a class="hk" href="{h["path"]}"><div class="hkmap">{HK.route_svg(h, 120, 90)}</div><div class="evb"><h3>{esc(h["name"])}</h3>'
            f'<div class="small muted">{esc(h["place"]) + " · " if h["place"] else "Near "}{esc(h["town"])}</div>'
            f'<div class="small hkstats"><b>{h["miles"]} mi</b>{"<i>est.</i>" if est else ""} · {climb_txt(h)} climb · {esc(h["diff"])}</div></div>{heart(h)}</a>')


def page_hikes(S, hikes, presented=""):
    towns = sorted({h["town"] for h in hikes})
    by_q = sorted(hikes, key=lambda h: (-h["quality"]["score"], h["name"]))
    first = "".join(row(h) for h in by_q[:30])
    town_opts = '<option value="">All towns and areas</option>' + "".join(f'<option value="{esc(t)}">{esc(t)}</option>' for t in towns)
    has_season = any(h["seasons"] for h in hikes)
    body = f'''<div class="top"><div class="row between"><h1>Hikes</h1><a class="iconbtn" href="/map.html#hikes" aria-label="Hikes map">{ic("map")}</a></div>
<p class="small muted">{len(hikes)} hikes from OpenStreetMap and park, forest and state trail data. Numbers marked <span class="est estimated">Estimated</span> are computed from the map line and USGS elevation.</p>
<label class="searchf">{ic("search")}<input id="hq" type="search" placeholder="Search hikes, parks, towns" aria-label="Search hikes"></label>
<label class="selectf"><span class="sr">Town or area</span><select id="htown" aria-label="Town or area">{town_opts}</select></label></div>
<div class="fl"><div class="chips" role="group" aria-label="Difficulty"><button class="chip" data-hd="Easy" aria-pressed="false">Easy</button><button class="chip" data-hd="Moderate" aria-pressed="false">Moderate</button><button class="chip" data-hd="Hard" aria-pressed="false">Hard</button></div>
<div class="chips" role="group" aria-label="Length"><button class="chip" data-hl="0-2" aria-pressed="false">Under 2 mi</button><button class="chip" data-hl="2-5" aria-pressed="false">2 to 5 mi</button><button class="chip" data-hl="5-10" aria-pressed="false">5 to 10 mi</button><button class="chip" data-hl="10-999" aria-pressed="false">10+ mi</button></div>
<div class="chips" role="group" aria-label="More filters"><button class="chip" data-hf="dog" aria-pressed="false">🐕 Dogs allowed</button>{'<button class="chip" data-hf="season" aria-pressed="false">Season listed</button>' if has_season else ''}<button class="chip" data-hf="paved" aria-pressed="false">Paved</button><button class="chip" data-hf="near" aria-pressed="false">{ic("locate", "s16")} Near me</button></div>
<p class="small muted" style="margin:6px 20px 0">Dog and season filters only use hikes where a park page or map data says so.</p></div>
{presented}<div class="count"><span id="hcount">{len(hikes)} hikes</span><span class="ink" style="font-weight:700" id="hsort">Best data first</span></div>
<div id="hlist">{first}</div><div style="padding:12px 20px"><button class="btn outline block" id="hmore">Show more</button></div>
<div id="hnone" hidden><div class="empty"><div class="emo">🥾</div><h2>No hikes match</h2><p>Try another town or fewer filters.</p></div></div>
<p class="small muted attrib">Trail lines © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors (ODbL), National Park Service, USDA Forest Service, Utah UGRC. Elevation: USGS 3DEP.</p>'''
    return S.page("/hikes.html", "Hikes", body, "Map", page_id="hikes", scripts=("/assets/hikes.js",),
                  desc=f"{len(hikes)} hikes across southern Utah, northern Arizona and the Mesquite area, with maps, elevation and directions.")


def page_hike(S, h, evs, nws_block, attribution, camping=None, sponsor_html=""):
    share_url = S.abs(h["path"])
    fsrc = h["field_sources"]
    d, c, df = h["distance"], h["climb"], h["difficulty"]
    stat = lambda v, k, st: f'<div class="stat"><b>{v}</b><span>{k}</span>{HK.badge(st)}</div>'  # noqa: E731
    dkind = d["kind"]
    stats = (stat(f'{d["value"]} mi', esc(dkind.capitalize()), d["status"]) +
             (stat(f'{c["value"]:,} ft', "Climb (high minus low)" if c["status"] == "estimated" else esc((c.get("kind") or "Climb").capitalize()), c["status"]) if c else "") +
             stat(esc(h["diff"]), "Difficulty", (df or {}).get("status", "estimated")))
    if d["status"] == "estimated":
        note = f'Mapped line is {d["one_way_mi"]} mi one way{"" if h["loop"] else ", doubled for out and back"}.'
    else:
        note = f'Official figure from <a href="{esc(fsrc["distance"]["url"])}" target="_blank" rel="noopener">{esc(fsrc["distance"]["name"])}</a>. Our map line measures {d.get("calc_mi")} mi.'
    tg = []
    if h["dogs"]:
        tg.append(f'<span class="tag">{"Dogs allowed" if h["dogs"]["value"] else "No dogs"}{" (leashed)" if h["dogs"].get("leash") else ""}</span>')
    if h["seasons"]:
        tg.append(f'<span class="tag">{" · ".join(s.capitalize() for s in h["seasons"])}</span>')
    if h["permit"] and h["permit"]["value"]:
        tg.append('<span class="tag coral">Permit or reservation required</span>')
    if h["fee"] and h["fee"]["value"]:
        tg.append('<span class="tag">Fee</span>')
    if "paved" in h["tags"]:
        tg.append('<span class="tag">Paved</span>')
    if "ada" in h["tags"]:
        tg.append('<span class="tag fam">ADA accessible (UGRC)</span>')
    if "seasonal" in h["tags"]:
        tg.append('<span class="tag">Seasonal (NPS)</span>')
    gt = "".join(f'<li>{esc(g["text"])} <span class="muted small">({esc(g["src"]["name"])}{", estimate" if g["src"]["status"] == "estimated" else ""})</span></li>' for g in h["getting_there"])
    th = h["trailhead"]
    th_note = (f'{esc(th["name"] or "Mapped trailhead")} · {th["lat"]:.5f}, {th["lon"]:.5f}' +
               ("" if th["status"] in ("sourced", "verified") else ' <span class="est estimated">Estimated start</span>'))
    near = HK.nearby_events(h, evs)
    near_html = "".join(f'<a class="nev" href="{e["path"]}"><b>{esc(e["title"])}</b><span>{esc(e["short"])} · {esc(e["town"] or e["place"])} · {dist:.0f} mi</span></a>' for dist, e in near)
    rows = []
    labels = {"geometry": "Route line", "trailhead": "Trailhead", "distance": "Distance", "climb": "Climb", "difficulty": "Difficulty",
              "dogs": "Dogs", "season": "Season", "permit": "Permit", "seasonal_note": "Seasonal note"}
    for k, lab in labels.items():
        s = fsrc.get(k)
        if not s:
            continue
        nm = esc(s.get("name") or "")
        link = f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{nm}</a>' if s.get("url") else nm
        rows.append(f'<tr><th scope="row">{lab}</th><td>{link}{(" · " + esc(s["note"])) if s.get("note") else ""}</td><td>{HK.badge(s.get("status")) or "Mapped data"}</td></tr>')
    lg = h.get("legacy")
    legacy = ""
    if lg:
        bits = []
        if lg.get("description"):
            bits.append(f'<p>{esc(HK.nodash(lg["description"]))}</p>')
        facts = []
        if lg.get("kid_friendly") is not None:
            facts.append("Kid friendly: " + ("yes" if lg["kid_friendly"] else "no"))
        if lg.get("dog_friendly") is not None:
            facts.append("Dogs: " + ("yes" if lg["dog_friendly"] else "no"))
        if lg.get("best_seasons"):
            facts.append("Seasons: " + ", ".join(lg["best_seasons"]))
        if lg.get("directions_notes"):
            facts.append("Getting there: " + HK.nodash(lg["directions_notes"]))
        if lg.get("safety_notes"):
            facts.append("Safety: " + HK.nodash(lg["safety_notes"]))
        if facts:
            bits.append("<ul>" + "".join(f"<li>{esc(f)}</li>" for f in facts) + "</ul>")
        legacy = (f'<details class="legacy"><summary>From our earlier trail list <span class="est unverified">Unverified</span></summary>'
                  f'<p class="small muted">Not checked against an official source yet. Use as a hint only.</p>{"".join(bits)}</details>')
    nps = (f'<div class="about"><b>National Park Service</b><p>{esc(h["nps_summary"])}</p><a class="ink small" style="font-weight:700" href="{esc(h["official_url"])}" target="_blank" rel="noopener">Official page {ic("ext", "s16")}</a></div>'
           if h.get("nps_summary") else "")
    camp = ""
    if camping:
        items = []
        for x in camping["near_hikes"].get(h["id"], []):
            cf = camping["facilities"].get(x["id"])
            if not cf or cf.get("review_status") != "approved":
                continue
            sites = f' · {cf["campsites"]} sites' if cf.get("campsites") else ""
            res = "Reservable on Recreation.gov" if cf["reservable"] else "First come, first served or call ahead"
            items.append(f'<a class="nev" href="{esc(cf["url"])}" target="_blank" rel="noopener"><b>{esc(cf["name"])}</b>'
                         f'<span>{x["mi"]} mi straight line · {esc(cf["org"] or "")}{sites} · {res}</span></a>')
        if items:
            camp = (f'<div class="section" style="margin-left:0;margin-right:0"><h2>Nearby camping</h2><span class="small muted">within {camping["radius_mi"]} mi</span></div>'
                    f'<div class="nevs camping">{"".join(items[:4])}</div><p class="small muted" style="margin-top:6px">Campground data: '
                    f'<a href="https://ridb.recreation.gov/" target="_blank" rel="noopener">Recreation.gov (RIDB)</a>, public domain. Check dates, fees and closures on Recreation.gov.</p>')
    mapdata = {"g": h["geometry"], "th": [th["lat"], th["lon"]], "name": h["name"]}
    sp = esc(json.dumps(save_payload(h)))
    osm = any(s["src"].startswith("osm") for s in h["sources"])
    attrib = ('Map and route data © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors, ODbL. ' if osm else "") + \
        "Elevation: USGS 3DEP (public domain). " + \
        ", ".join(sorted({s["name"] for s in h["sources"] if not s["src"].startswith("osm") and s["src"] != "legacy"}))
    body = f'''<div class="hero tall hikehero"><div id="hmap" class="hmap" aria-label="Route map of {esc(h["name"])}">{HK.route_svg(h, 390, 260)}<button class="btn outline hmapbtn" id="hmapbtn" type="button">{ic("map", "s16")} Open interactive map</button></div>{_backbar(h, share_url)}</div>
<main class="sb"><p class="micro" style="color:var(--sky-ink)">🥾 {esc(h["place"]) + " · " if h["place"] else ""}Near {esc(h["town"])}</p><h1 style="margin-top:4px">{esc(h["name"])}</h1>
<div class="stats">{stats}</div><p class="small muted" style="margin-top:6px">{note}</p>
<div class="section" style="margin-left:0;margin-right:0"><h2>Elevation</h2>{HK.badge(c["status"]) if c else ""}</div>
{HK.profile_svg(h) or '<p class="small muted">No elevation profile.</p>'}{f'<p class="small muted">High {c["high_ft"]:,} ft, low {c["low_ft"]:,} ft, from USGS 10 m elevation along the mapped line. Total climbing on rolling trails is more than high minus low.</p>' if c and c.get("high_ft") else ""}
<div class="section" style="margin-left:0;margin-right:0"><h2>Getting there</h2></div>
<div class="kv">{ic("pin")}<div><b>Trailhead</b>{th_note}</div></div>
<ul class="gt">{gt}</ul>
<div class="row gap8" style="margin-top:10px"><a class="btn primary" style="flex:1" href="{h["dir_google"]}" target="_blank" rel="noopener">{ic("nav")} Google Maps</a><a class="btn outline" style="flex:1" href="{h["dir_apple"]}" target="_blank" rel="noopener">{ic("nav")} Apple Maps</a></div>
<p class="small muted" style="margin-top:6px">Roads to many trailheads are dirt and can wash out. Check conditions with the land manager.</p>
{nws_block("hike", None, h["tz"], h["place"] or h["town"], round(th["lat"], 4), round(th["lon"], 4), live=True)}
{f'<div class="row gap6 wrap" style="margin-top:12px">{"".join(tg)}</div>' if tg else ''}
{nps}{legacy}
{camp}{sponsor_html}{f'<div class="section" style="margin-left:0;margin-right:0"><h2>Events nearby</h2><span class="small muted">within 25 mi</span></div><div class="nevs">{near_html}</div>' if near else ''}
<div class="row gap8" style="margin-top:16px"><button class="btn outline" style="flex:1" data-save="{sp}" aria-pressed="false">{ic("heart")}<span data-save-label>Save</span></button><button class="btn outline" style="flex:1" data-share-url="{share_url}" data-share-title="{esc(h["name"])}">{ic("share")} Share</button></div>
<a class="btn outline block" style="margin-top:10px" href="{h["path"]}route.gpx" download="{h["slug"]}.gpx">{ic("dl")} Download GPX</a>
<div class="section" style="margin-left:0;margin-right:0"><h2>Where this comes from</h2></div>
<table class="srcs"><thead><tr><th scope="col">Field</th><th scope="col">Source</th><th scope="col">Status</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p class="small muted" style="margin-top:8px">Data quality {h["quality"]["score"]}/100 · {('Added automatically. Spot something off? <a class="ink" href="' + IG_URL + '" target="_blank" rel="noopener">Let us know</a>') if h.get("review_mode") in ("auto", "auto_demo") else "Demo approval, not reviewed by Out N About yet" if S.demo else "Reviewed by Out N About"}. Always check current conditions, closures and flash flood risk before you go.</p>
<p class="small muted attrib">{attrib}</p></main>'''
    tdesc = f'{d["value"]} mi{" (est.)" if d["status"] == "estimated" else ""} · {climb_txt(h)} climb · {h["diff"]}. {(h["place"] + ", near ") if h["place"] else "Near "}{h["town"]}.'
    return S.page(h["path"], h["name"], body, "Map", page_id="hike", og_image=h["path"] + "share.png", desc=tdesc, og_type="article",
                  data=mapdata, scripts=("/assets/hike.js",))


def _backbar(h, share_url):
    return (f'<div class="heroBtns"><a class="iconbtn glass" href="/hikes.html" data-back aria-label="Back">{ic("back")}</a>'
            f'<div class="row gap8"><button class="iconbtn glass" data-share-url="{esc(share_url)}" data-share-title="{esc(h["name"])}" aria-label="Share">{ic("share")}</button>'
            f'{heart(h, "glass iconbtn")}</div></div>')


def lines_file(hikes):
    from shapely.geometry import LineString
    out = []
    for h in hikes:
        g = LineString([(lo, la) for la, lo in h["geometry"]]).simplify(0.0002)
        out.append([h["slug"], [[round(y, 4), round(x, 4)] for x, y in g.coords]])
    return out
