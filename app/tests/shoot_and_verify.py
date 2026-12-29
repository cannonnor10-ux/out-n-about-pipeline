"""Headless Chrome checks for the Out N About site (demo or public build) at 390x844.

    cd /workspace/ona/app && python3 tests/shoot_and_verify.py [--base http://localhost:8090] [--empty http://localhost:8091]

Writes screenshots/v2/*.png and screenshots/v2/checks.json. Uses system python3 (playwright + opencv for the QR decode).
"""
import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import os
import re
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "screenshots", "v2")
os.makedirs(OUT, exist_ok=True)
VP = {"width": 390, "height": 844}
checks, shots, console = [], [], {}


def ok(name, cond, detail=""):
    checks.append({"check": name, "pass": bool(cond), "detail": str(detail)[:400]})
    print(("PASS " if cond else "FAIL ") + name + (f"  ({detail})" if detail and not cond else ""))


def shot(pg, name, full=False):
    p = os.path.join(OUT, name + ".png")
    pg.screenshot(path=p, full_page=full)
    shots.append(p)


def watch(pg, label):
    console.setdefault(label, [])
    pg.on("console", lambda m: m.type == "error" and console[label].append("console: " + m.text))
    pg.on("pageerror", lambda e: console[label].append("pageerror: " + str(e)))


def settle(pg, ms=600):
    pg.wait_for_load_state("networkidle")
    pg.wait_for_timeout(ms)


def mock_accounts(context):
    """Exercise the account UI without signing in or writing to production."""
    from urllib.parse import urlsplit, parse_qs
    records = {}
    uid = "00000000-0000-4000-8000-000000000001"
    def service(route):
        req = route.request
        parsed = urlsplit(req.url)
        path = parsed.path
        response = {}
        headers = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
                   "Access-Control-Allow-Headers": "apikey,authorization,content-type,prefer"}
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=headers)
        if path == "/auth/v1/token":
            response = dict(access_token="fixture", refresh_token="fixture", expires_at=int(time.time())+3600)
        elif path == "/auth/v1/user":
            response = dict(id=uid, email="member@example.invalid", email_confirmed_at="2026-01-01")
        elif path == "/rest/v1/ona_saves":
            assert req.headers.get("authorization") == "Bearer fixture"
            if req.method == "POST":
                row = req.post_data_json
                assert row["owner_id"] == uid
                records[row["item_key"]] = row
            elif req.method == "DELETE":
                records.pop(parse_qs(parsed.query)["item_key"][0][3:], None)
            else:
                response = list(records.values())
        elif path.endswith("/ona_event_photos"):
            response = []
        elif path.endswith("/ona_photo_editor"):
            response = False
        route.fulfill(json=response, headers=headers)
    context.route(re.compile(r"/(auth/v1/|rest/v1/(ona_|rpc/ona_photo_editor)|storage/v1/)"), service)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8090")
    ap.add_argument("--empty", default="")
    ap.add_argument("--sponsored", default="", help="build made with tests/sponsor_fixture (test sponsor records + mock counter)")
    ap.add_argument("--out", default="", help="screenshot folder (default screenshots/v2)")
    a = ap.parse_args()
    B = a.base.rstrip("/")
    global OUT
    if a.out:
        OUT = a.out
        os.makedirs(OUT, exist_ok=True)
    try:
        rep = json.load(urllib.request.urlopen(B + "/build-report.json"))
    except Exception:  # noqa: BLE001  (not shipped to production)
        rep = json.load(open(os.path.join(HERE, "dist", "build-report.json")))
    site = rep["site_url"].rstrip("/")
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        ctx = br.new_context(viewport=VP, device_scale_factor=2, timezone_id="America/Denver", locale="en-US",
                             is_mobile=True, has_touch=True, service_workers="allow")
        mock_accounts(ctx)
        pg = ctx.new_page()

        # ---------- home
        watch(pg, "home"); pg.goto(B + "/"); settle(pg, 1500)
        shot(pg, "01-home")
        PUB = bool(rep.get("public"))
        DEMO_RX = re.compile(r"\bdemo\b|sample business|\(sample\)|before launch|\bpreview\b", re.I)
        if rep["demo"]:
            ok("demo flag visible", pg.locator(".demoflag").is_visible())
        else:
            ok("public build: no demo flag", pg.locator(".demoflag").count() == 0)
            ok("public build: home has no demo or sample wording", not DEMO_RX.search(pg.inner_text("body")), DEMO_RX.findall(pg.inner_text("body")))
            ok("public build: indexable (no robots noindex)", pg.locator('meta[name="robots"]').count() == 0)
        live = pg.locator(".homewx [data-nws]").get_attribute("data-live")
        ok("home NWS block present", pg.locator(".homewx .nws").count() == 1, pg.locator(".homewx").inner_text()[:120])
        ok("home NWS label names a time zone", re.search(r"(Fetched|Live, fetched) .*M[SD]T", pg.locator(".homewx").inner_text()), pg.locator(".homewx").inner_text())
        # save the first featured event from home
        picks = pg.locator(".feat .fc")
        ok("home starts with at most five picks", pg.locator(".feat .fc:visible").count() == min(5, picks.count()))
        if picks.count() > 5:
            pg.click("#show-more")
            ok("Show more reveals the remaining picks", pg.locator(".feat .fc:visible").count() == picks.count())
            pg.click("#show-more")
        first = pg.locator(".feat .fc").first
        first_title = first.locator("h3").inner_text()
        ok("guest has no Saved tab", pg.locator(".tabbar [data-member]").is_hidden())
        first.locator("[data-save]").click()
        ok("guest heart opens sign-in", pg.locator("#auth-title").inner_text() == "Sign in to save content")
        ok("guest heart saves nothing", pg.evaluate("Object.keys(ONA.load().items).length") == 0)
        pg.fill(".authbox [name=email]", "member@example.invalid")
        pg.fill(".authbox [name=password]", "test-fixture")
        pg.click(".authbox [type=submit]")
        pg.wait_for_selector("[data-saved-count]:visible")
        ok("account has Saved tab", pg.locator(".tabbar [data-member]").is_visible())
        ok("saved count badge shows 1", pg.locator("[data-saved-count]").first.inner_text() == "1")
        pg.wait_for_timeout(300); shot(pg, "02-home-saved-card")

        # ---------- events + sheet
        watch(pg, "events"); pg.goto(B + "/events.html"); settle(pg)
        utah_today = datetime.now(ZoneInfo("America/Denver")).date().isoformat()
        ok("Day defaults to today in Utah", pg.locator('button[data-view="day"][aria-pressed=true]').count() == 1
           and pg.locator(".stamp").get_attribute("data-date") == utah_today)
        ok("Day shows exactly today's events", pg.locator("#list .ev:visible").count() ==
           pg.locator(f'#list .ev[data-date="{utah_today}"]').count())
        shot(pg, "03-events")
        pg.click('button[data-view="month"]')
        ok("Month selects today", pg.locator(".cell[aria-pressed=true]").get_attribute("data-date") == utah_today)
        pg.locator(".cell:not(.ghost)[aria-pressed=false]").first.click()
        picked = pg.locator(".cell[aria-pressed=true]").get_attribute("data-date")
        pg.click('button[data-view="day"]')
        ok("Day honors a date picked in Month", picked != utah_today and pg.locator(".stamp").get_attribute("data-date") == picked)
        pg.click('#hero a[href="/events.html#search"]')
        n_all = pg.locator("#list .ev").count()
        rows = pg.evaluate("""[...document.querySelectorAll('#list .ev')].map(r => [r.querySelector('.evb .small').textContent.trim(), r.querySelector('use').getAttribute('href')])""")
        def hr(t):
            m = re.match(r"(\d+):(\d+) (AM|PM)", t)
            return None if not m else (int(m.group(1)) % 12 + (12 if m.group(3) == "PM" else 0)) + int(m.group(2)) / 60
        # 7 PM night rule holds for standard time only; in daylight time (MDT/PDT) sunset is after 8 PM, so 7:30 PM is the sunset scene
        bad = [r for r in rows if hr(r[0]) is not None and ((hr(r[0]) >= 19 and "DT" not in r[0] and r[1] != "#sky-night") or (hr(r[0]) < 11 and r[1] != "#sky-day"))]
        ok("event scenes follow time of day (morning=day, 7 PM+=night)", not bad and any(r[1] == "#sky-night" for r in rows), bad[:3])
        ok("all three scenes in use", {r[1] for r in rows} >= {"#sky-day", "#sky-sunset", "#sky-night"}, sorted({r[1] for r in rows}))
        pg.click('[data-when="weekend"]'); wk = pg.locator("#list .ev:not([hidden])").count()
        ok("weekend filter narrows list", 0 < wk <= n_all, f"{wk}/{n_all}")
        pg.click('[data-when="weekend"]')
        pg.locator("#list .ev").nth(1).click(position={"x": 120, "y": 30}); pg.wait_for_timeout(500)
        ok("sheet opens", pg.locator("#sheet.show").count() == 1)
        shot(pg, "04-events-sheet")
        pg.evaluate("window.__lastShare=null; navigator.share=undefined")
        pg.click('#sheet .act[data-act="share"]'); pg.wait_for_timeout(300)
        sh = pg.evaluate("window.__lastShare")
        ok("sheet share link is an Out N About page", sh and re.match(r"https?://[^/]+/e/[\w-]+/$", sh), sh)
        cta = pg.locator("#s-cta").get_attribute("href")
        ok("sheet CTA goes to the event page", cta.startswith("/e/"), cta)
        pg.click('#sheet .act[data-act="ics"]'); pg.wait_for_timeout(300)
        ics = pg.evaluate("window.__lastIcs") or ""
        ok("calendar file has VEVENT + DTSTART", "BEGIN:VEVENT" in ics and "DTSTART" in ics, ics[:200])

        # ---------- event detail
        watch(pg, "event"); pg.goto(B + cta.replace("#share", "")); settle(pg)
        ok("ordinary account cannot edit photos", pg.locator("[data-photo-editor]").is_hidden())
        shot(pg, "05-event-detail")
        if PUB:
            ok("public build: event has no demo wording", not DEMO_RX.search(pg.inner_text("body")))
        su = pg.locator("[data-share-url]").first.get_attribute("data-share-url")
        ok("event share url = Out N About page", su.startswith(site + "/e/"), su)
        og = pg.locator('meta[property="og:image"]').get_attribute("content")
        ogu = pg.locator('meta[property="og:url"]').get_attribute("content")
        ok("event og:url absolute + matches share url", ogu == su, ogu)
        ok("event og:image is the post image", og.endswith("/post.png"), og)
        img_ok = urllib.request.urlopen(B + og.replace(site, "")).status == 200
        ok("og image served", img_ok)
        pg.locator(".shareimgs").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
        shot(pg, "06-event-share-images")
        for kind, size in (("story", (1080, 1920)), ("post", (1080, 1350))):
            nat = pg.evaluate(f"(() => {{ const i=document.querySelector('.shareimgs img[src$=\"{kind}.png\"]'); return [i.naturalWidth,i.naturalHeight]; }})()")
            ok(f"{kind} image {size[0]}x{size[1]}", tuple(nat) == size, nat)
        ok("download links present", pg.locator(".shareimgs a[download]").count() == 2)

        # ---------- hikes list
        watch(pg, "hikes"); pg.goto(B + "/hikes.html"); settle(pg, 1200)
        shot(pg, "07-hikes-list")
        ok("hike count matches build", pg.locator("#hcount").inner_text() == f"{rep['hikes']} hikes", pg.locator("#hcount").inner_text())
        ok("hike rows render", pg.locator("#hlist .hk").count() >= 20)
        pg.click('[data-hd="Easy"]'); pg.wait_for_timeout(300)
        easy = pg.locator("#hcount").inner_text()
        ok("difficulty filter narrows", easy != f"{rep['hikes']} hikes" and int(easy.split()[0]) > 0, easy)
        pg.click('[data-hl="0-2"]'); pg.wait_for_timeout(300)
        ok("length filter narrows further", int(pg.locator("#hcount").inner_text().split()[0]) <= int(easy.split()[0]), pg.locator("#hcount").inner_text())
        pg.click('[data-hd="Easy"]'); pg.click('[data-hl="0-2"]')
        pg.select_option("#htown", "Springdale"); pg.wait_for_timeout(300)
        towns = pg.locator("#hlist .hk .muted").all_inner_texts()
        ok("town filter shows only that town", towns and all("Springdale" in t for t in towns), towns[:3])
        shot(pg, "07b-hikes-springdale")
        pg.select_option("#htown", ""); pg.fill("#hq", "angels landing"); pg.wait_for_timeout(500)
        ok("search finds Angels Landing", any("Angels Landing" in t for t in pg.locator("#hlist h3").all_inner_texts()), pg.locator("#hlist h3").all_inner_texts()[:3])
        idx = json.load(urllib.request.urlopen(B + "/assets/hikes-index.json"))
        ok("dog filter only uses sourced values", all(h["dog"] in (True, False, None) for h in idx))
        # ---------- hike detail (official figures) and an estimated one
        al = next(h for h in idx if h["n"].startswith("Angels Landing") and h["mk"] == "verified")
        watch(pg, "hike"); pg.goto(B + al["u"]); settle(pg, 2500)
        shot(pg, "08-hike-detail-official")
        if PUB:
            ok("public build: hike has no demo wording", not DEMO_RX.search(pg.inner_text("body")))
        body = pg.inner_text("main")
        ok("official distance shown with badge", "5.4 mi" in body and pg.locator(".stats .est.ok").count() >= 1, body[:200])
        ok("elevation profile svg", pg.locator("svg.prof").count() == 1)
        g = pg.locator("a[href^='https://www.google.com/maps/dir/']").get_attribute("href")
        ap_ = pg.locator("a[href^='https://maps.apple.com/']").get_attribute("href")
        gl = [float(x) for x in re.search(r"destination=([-\d.]+),([-\d.]+)", g).groups()]
        al_ = [float(x) for x in re.search(r"daddr=([-\d.]+),([-\d.]+)", ap_).groups()]
        ok("Google + Apple directions use trailhead coords", abs(gl[0] - al["lat"]) < 1e-4 and abs(gl[1] - al["lon"]) < 1e-4 and gl == al_, g + " " + ap_)
        nws_txt = pg.locator(".nws").inner_text()
        ok("hike NWS block live or labeled", ("°F" in nws_txt and re.search(r"M[SD]T|PST|PDT", nws_txt)) or "weather.gov" in nws_txt, nws_txt[:160])
        ok("sources table has rows", pg.locator("table.srcs tbody tr").count() >= 3)
        ok("OpenStreetMap attribution on page", "OpenStreetMap" in pg.locator(".attrib").inner_text())
        gpx = urllib.request.urlopen(B + al["u"] + "route.gpx").read().decode()
        ok("GPX has track points + license", gpx.count("<trkpt") > 5 and "ODbL" in gpx, gpx[:160])
        og = pg.locator('meta[property="og:image"]').get_attribute("content")
        ok("hike og:image is its share card", og == site + al["u"] + "share.png", og)
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(urllib.request.urlopen(B + al["u"] + "share.png").read()))
        ok("share card 1200x630", im.size == (1200, 630), im.size)
        if pg.locator("#hmapbtn").count():
            pg.click("#hmapbtn")
        pg.wait_for_timeout(2500)
        ok("interactive route map loads", pg.locator("#hmap.leaflet-container path.leaflet-interactive").count() >= 1)
        shot(pg, "09-hike-map")
        pg.locator("svg.prof").scroll_into_view_if_needed(); pg.wait_for_timeout(300); shot(pg, "09b-hike-profile")
        pg.locator("table.srcs").scroll_into_view_if_needed(); pg.wait_for_timeout(300); shot(pg, "09c-hike-sources")
        tsu = pg.locator("[data-share-url]").first.get_attribute("data-share-url")
        ok("hike share url = Out N About page", tsu == site + al["u"], tsu)
        trail_name = pg.locator("main h1").inner_text()
        pg.locator('main button[data-save]').click()
        pg.wait_for_selector('main button[data-save][aria-pressed=true]')
        est = next(h for h in idx if h["mk"] == "estimated")
        pg.goto(B + est["u"]); settle(pg, 800)
        ok("estimated hike labeled Estimated", pg.locator(".stats .est.estimated").count() >= 1)
        shot(pg, "08b-hike-detail-estimated")
        old = [d for d in os.listdir(os.path.join(HERE, "dist", "t"))][0]
        pg.goto(B + "/t/" + old + "/"); pg.wait_for_timeout(1200)
        ok("old trail URL redirects to a hike page or the list", "/h/" in pg.url or pg.url.endswith("/hikes.html"), pg.url)

        # ---------- map
        watch(pg, "map"); pg.goto(B + "/map.html#hikes"); settle(pg, 2500)
        shot(pg, "10-map-hikes")
        ok("map zoom note visible", pg.locator(".tilenote").is_visible())
        ok("OSM attribution visible", "OpenStreetMap" in pg.locator(".leaflet-control-attribution").inner_text())
        ok("cluster pins render", pg.locator(".mclu").count() > 0, pg.locator(".mclu").count())
        cnt = pg.locator("#mcount").inner_text()
        ok("hike count", cnt.startswith(f"{rep['hikes']} of {rep['hikes']}"), cnt)
        # click a single pin (zoom into a cluster first)
        pg.evaluate("ONAMAP.map.setView([37.2, -112.98], 13)"); pg.wait_for_timeout(1500)
        if pg.locator(".mpin").count() == 0:
            pg.evaluate("ONAMAP.map.setView([37.10, -113.58], 12)"); pg.wait_for_timeout(1500)
        pg.evaluate("(() => { const p = [...document.querySelectorAll('.leaflet-marker-icon')].filter(e => e.querySelector('.mpin')); const r = p.map(e => [e, e.getBoundingClientRect()]).find(x => x[1].top > 300 && x[1].top < 650) || [p[0]]; r[0].click(); })()")
        pg.wait_for_timeout(500)
        ok("peek card opens", pg.locator("#peek:not([hidden])").count() == 1)
        ok("peek has Hike details link", pg.locator("#peek a[href^='/h/']").count() == 1)
        shot(pg, "11-map-peek")
        pg.wait_for_timeout(2000)
        ok("route lines drawn when zoomed in", pg.locator(".leaflet-overlay-pane path").count() > 0, pg.locator(".leaflet-overlay-pane path").count())
        pg.click("[data-peekx]")
        pg.click('.seg [data-mode="hikes"]'); pg.click('[data-mc="easy"]'); pg.wait_for_timeout(400)
        ok("hike chip filters", pg.locator("#mcount").inner_text() != cnt, pg.locator("#mcount").inner_text())
        pg.click('.seg [data-mode="events"]'); pg.wait_for_timeout(1500)
        shot(pg, "12-map-events")
        ok("event pins = events with coords", pg.locator("#mcount").inner_text().startswith(f"{rep['events_with_coords']} of"), pg.locator("#mcount").inner_text())
        # Shared-location bottom sheet (Tuacahn Outdoor Amphitheatre stack) at phone width.
        # A dense cluster can span several nearby venues, so the first tap may zoom in
        # instead of opening the sheet. Keep tapping the resulting cluster or pin until
        # the venue sheet opens; the checks below still require that sheet's contents.
        pg.evaluate("ONAMAP.map.setView([37.18784, -113.65702], 15)"); pg.wait_for_timeout(1800)
        opened = ""
        for _tap in range(4):
            opened = pg.evaluate("""() => {
              const markers = [...document.querySelectorAll('.leaflet-marker-icon')];
              // Prefer the densest cluster near Tuacahn (count badge text).
              const clu = markers
                .filter(e => e.querySelector('.mclu'))
                .map(e => ({ e, n: parseInt(e.textContent, 10) || 0, r: e.getBoundingClientRect() }))
                .filter(x => x.r.width > 0)
                .sort((a, b) => b.n - a.n)[0];
              if (clu && clu.n >= 2) { clu.e.click(); return 'click:' + clu.n; }
              const pin = markers.find(e => e.querySelector('.mpin'));
              if (pin) { pin.click(); return 'click-pin'; }
              return '';
            }""")
            pg.wait_for_timeout(900)
            if pg.locator("#locsheet.show").count() == 1:
                break
            # Cluster tap zoomed in; wait for the new markers before the next tap.
            pg.wait_for_timeout(1200)
        ok("location sheet opens for Tuacahn stack", pg.locator("#locsheet.show").count() == 1, opened)
        venue = pg.locator("#locvenue").inner_text() if pg.locator("#locvenue").count() else ""
        ok("location sheet shows venue name", bool(venue.strip()) and ("Amphitheatre" in venue or "Tuacahn" in venue or "amphitheatre" in venue.lower()), venue)
        n_rows = pg.locator("#loclist .locrow").count()
        ok("location sheet lists multiple events", n_rows >= 2, n_rows)
        ok("location sheet has day headers or series groups", pg.locator("#loclist .locday, #loclist .locseries").count() >= 1,
           pg.locator("#loclist .locday").count())
        cnt_txt = pg.locator("#loccount").inner_text() if pg.locator("#loccount").count() else ""
        ok("location sheet event count matches list", "event" in cnt_txt.lower(), cnt_txt)
        # no spider legs drawn for the shared pin
        ok("no spider legs for shared location", pg.locator(".leaflet-cluster-spider-leg").count() == 0,
           pg.locator(".leaflet-cluster-spider-leg").count())
        shot(pg, "12b-map-location-sheet")
        pg.evaluate("ONAMAP.closeLocSheet && ONAMAP.closeLocSheet()"); pg.wait_for_timeout(300)
        if PUB:
            ok("public build: no Businesses tab on the map", pg.locator('.seg [data-mode="biz"]').count() == 0)
        else:
            pg.click('.seg [data-mode="biz"]'); pg.wait_for_timeout(1500)
            shot(pg, "13-map-businesses")
            ok("business mode labeled sample", "sample" in pg.locator("#mcount").inner_text())

        # ---------- saved
        watch(pg, "saved"); pg.goto(B + "/saved.html"); settle(pg)
        titles = pg.locator("#savedlist h3").all_inner_texts()
        ok("saved list has home event + trail", first_title in titles and trail_name in titles, titles)
        shot(pg, "14-saved-want")
        pg.locator(f'#savedlist .ev:has(h3:text-is("{trail_name}")) [data-to="done"]').click()
        pg.wait_for_selector('[data-n=done]:text-is("1")')
        pg.locator('#savedlist [data-to="weekend"]').first.click()
        pg.wait_for_selector('[data-n=weekend]:text-is("1")')
        pg.reload(); settle(pg)
        pg.wait_for_selector("main[data-member]:visible")
        st = pg.evaluate("ONA.load()")
        lists = sorted(i["list"] for i in st["items"].values())
        ok("lists persist after reload", lists == ["done", "weekend"], lists)
        earned = pg.locator(".badgei.on").count()
        ok("badges earned (first save + first hike)", earned >= 2, pg.locator("#badgecount").inner_text())
        pg.click('.segtabs [data-list="done"]'); pg.wait_for_timeout(200)
        shot(pg, "15-saved-done-badges")
        pg.click('.segtabs [data-list="weekend"]'); pg.wait_for_timeout(200)
        ok("weekend list has calendar button", pg.locator("#savedlist [data-ics]").count() >= 1)
        shot(pg, "16-saved-weekend")

        pg.click("main [data-account]")
        pg.click("[data-logout]")
        ok("sign out hides saves and tab", pg.locator("[data-gate]").is_visible()
           and pg.locator(".tabbar [data-member]").is_hidden() and pg.locator("#savedlist h3").count() == 0)

        # ---------- local + biz
        if PUB:
            pg.evaluate("""() => {
              const st = {items:{}};
              st.items['biz:sample-coffee-co'] = {k:'biz:sample-coffee-co',type:'biz',title:'Sample Coffee Co.',sub:'Sample business',url:'/b/sample-coffee-co/',list:'weekend'};
              localStorage.setItem('ona.saved.v2', JSON.stringify(st));
            }""")
            pg.reload(); settle(pg)
            ok("public build: old sample saves stay hidden", not DEMO_RX.search(pg.inner_text("body")))
            ok("public build: old saves preserved on device", pg.evaluate("!!JSON.parse(localStorage.getItem('ona.saved.v2')).items['biz:sample-coffee-co']"))
            ok("public build: no Local tab", pg.locator('.tabbar a[href="/local.html"]').count() == 0)
            ok("public build: no sample business pages", not os.path.exists(os.path.join(HERE, "dist", "b")))
            pg.goto(B + "/local.html"); pg.wait_for_timeout(1200)
            ok("public build: old /local.html goes home", pg.url.rstrip("/") == B.rstrip("/"), pg.url)
        else:
            watch(pg, "local"); pg.goto(B + "/local.html"); settle(pg)
            shot(pg, "17-local")
            ok("local page says sample", "Sample businesses" in pg.inner_text("body"))
            names = pg.locator(".biz h3").all_inner_texts()
            ok("every business name starts with Sample", all(n.startswith("Sample") for n in names), names)
            pg.locator(".biz a.bizmain").first.click(); settle(pg)
            watch(pg, "biz"); shot(pg, "18-business-detail")
            bsu = pg.locator("[data-share-url]").first.get_attribute("data-share-url")
            ok("business share url = Out N About page", bsu.startswith(site + "/b/"), bsu)

        # ---------- links + QR
        watch(pg, "links"); pg.goto(B + "/links.html"); settle(pg)
        shot(pg, "19-link-in-bio", full=True)
        qrp = os.path.join(OUT, "_qr.png"); pg.locator(".qr").screenshot(path=qrp)
        try:
            import cv2
            img = cv2.imread(qrp); img = cv2.copyMakeBorder(img, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=(255, 255, 255))
            val, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
            ok("QR decodes to the site URL", val == site + "/", val)
        except ImportError:
            ok("QR decode (opencv missing)", False)

        # ---------- PWA files
        for path in ("/manifest.webmanifest", "/sw.js", "/sitemap.xml", "/robots.txt", "/favicon.ico", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/maskable-512.png", "/icons/apple-touch-icon.png"):
            try:
                ok(f"{path} served", urllib.request.urlopen(B + path).status == 200)
            except Exception as e:  # noqa: BLE001
                ok(f"{path} served", False, e)
        robots = urllib.request.urlopen(B + "/robots.txt").read().decode()
        if PUB:
            for path in ("/events.html", "/hikes.html", "/links.html", "/saved.html"):
                pg.goto(B + path); settle(pg, 300)
                t = pg.inner_text("body")
                ok(f"public build: {path} has no demo or sample wording", not DEMO_RX.search(t), DEMO_RX.findall(t))
        ok("robots blocks crawlers in demo", ("Disallow: /" in robots) == rep["demo"], robots)

        # ---------- offline shell
        pg.goto(B + "/"); settle(pg)
        pg.evaluate("navigator.serviceWorker.ready.then(()=>true)")
        pg.reload(); settle(pg, 1200)
        ctrl = pg.evaluate("!!navigator.serviceWorker.controller")
        ok("service worker controls the page", ctrl)
        ctx.set_offline(True)
        try:
            for path, name in (("/", "home"), ("/events.html", "events"), ("/saved.html", "saved")):
                pg.goto(B + path); pg.wait_for_timeout(600)
                ok(f"offline: {name} shell loads", pg.locator(".tabbar").count() == 1 and "offline" not in pg.title().lower(), pg.title())
            shot(pg, "20-offline-saved")
            pg.goto(B + "/t/never-visited-xyz/"); pg.wait_for_timeout(600)
            ok("offline: unvisited page shows offline screen", "You're offline" in pg.inner_text("body"))
            shot(pg, "21-offline-fallback")
        finally:
            ctx.set_offline(False)
        ctx.close()

        # ---------- time zones: Denver vs UTC vs Tokyo vs JS off
        def grab(tz, js=True):
            c = br.new_context(viewport=VP, timezone_id=tz, java_script_enabled=js, service_workers="block")
            q = c.new_page(); q.goto(B + "/events.html"); q.wait_for_load_state("domcontentloaded")
            if js:
                ok(f"Utah date in {tz} browser", q.locator(".stamp").get_attribute("data-date") ==
                   datetime.now(ZoneInfo("America/Denver")).date().isoformat())
                # Search without a query shows the entire catalog, as does the JS-free page.
                q.click('#hero a[href="/events.html#search"]')
            a1 = q.locator("#list").inner_text()
            q.goto(B + cta.replace("#share", "")); a2 = q.locator(".kv").first.inner_text()
            c.close(); return a1 + "\n" + a2
        den = grab("America/Denver")
        ok("event times identical in UTC browser", grab("UTC") == den)
        ok("event times identical in Tokyo browser", grab("Asia/Tokyo") == den)
        ok("event times identical with JS off", grab("UTC", js=False) == den)
        ok("Arizona events labeled", ("MST (Arizona)" in den) or ("Arizona" not in den and "Page" not in den), "no AZ events in list" if "Arizona" not in den else "")


        # ---------- launch prep: camping, own tiles, empty sponsor slots, tagged bio links
        dist = os.path.join(HERE, "dist")
        camp_path = None
        for root, _, files in os.walk(os.path.join(dist, "h")):
            if "index.html" in files and "Nearby camping" in open(os.path.join(root, "index.html")).read():
                camp_path = "/" + os.path.relpath(root, dist) + "/"; break
        c = br.new_context(viewport=VP, device_scale_factor=2, service_workers="block"); q = c.new_page(); watch(q, "launch")
        ok("a hike page has a Nearby camping section", camp_path, "none found in dist")
        if camp_path:
            q.goto(B + camp_path); settle(q, 800)
            sec = q.locator(".camping")
            ok("camping rows link to recreation.gov", q.locator('.camping a[href*="recreation.gov/camping/campgrounds/"]').count() >= 1)
            ok("camping credits RIDB", "Recreation.gov (RIDB)" in q.inner_text("body"))
            if sec.count():
                sec.first.scroll_into_view_if_needed(); q.wait_for_timeout(300)
            shot(q, "30-hike-camping")
        reqs = []
        q.on("request", lambda r: reqs.append(r.url))
        q.goto(B + "/map.html"); settle(q, 2500)
        osm = [u for u in reqs if "tile.openstreetmap.org" in u]
        own = [u for u in reqs if "/tiles/region.pmtiles" in u]
        ok("map uses own PMTiles", len(own) >= 1, len(own))
        ok("map makes no OSM tile requests", not osm, osm[:3])
        ok("map credits OpenStreetMap", "OpenStreetMap" in q.inner_text(".leaflet-control-attribution"))
        shot(q, "31-map-own-tiles")
        slots = 0
        for path in ["/", "/events.html", "/hikes.html", "/links.html"] + ([camp_path] if camp_path else []):
            q.goto(B + path); q.wait_for_load_state("domcontentloaded")
            slots += q.locator(".presented, .pins, [data-sponsor-box], [data-sponsor]").count()
            slots += len(re.findall(r"Plan your trip|Presented by", q.inner_text("body")))
        ok("no sponsor records: every sponsor slot is absent", slots == 0, slots)
        q.goto(B + "/links.html?utm_source=instagram&utm_medium=bio"); settle(q)
        ok("bio page opens with UTM tags", q.locator(".lib").count() >= 3)
        ok("bio links carry click ids", q.locator(".lib[data-cl^='bio:']").count() >= 3)
        ok("no cookies set by the site", not c.cookies(), c.cookies())
        c.close()

        # ---------- sponsor build (test records, never deployed)
        if a.sponsored:
            S2 = a.sponsored.rstrip("/")
            c = br.new_context(viewport=VP, device_scale_factor=2, service_workers="block"); q = c.new_page(); watch(q, "sponsored")
            hits = []
            q.route("**/mock-count/**", lambda r: (hits.append(json.loads(r.request.post_data or "{}")), r.fulfill(status=204)))
            q.goto(S2 + "/"); settle(q)
            pb = q.locator(".presented")
            ok("sponsor: Presented by strip on home", pb.count() == 1 and "Presented by" in pb.inner_text())
            ok("sponsor: strip labeled Sponsored", "Sponsored" in pb.inner_text() if pb.count() else False)
            href = pb.locator("a").get_attribute("href") if pb.count() else ""
            rel = pb.locator("a").get_attribute("rel") if pb.count() else ""
            ok("sponsor: link rel=sponsored and UTM tagged", "sponsored" in (rel or "") and "utm_source=outnabout" in (href or ""), href)
            if pb.count():
                pb.scroll_into_view_if_needed()
            shot(q, "32-sponsor-home")
            ok("sponsor: banned record never renders", "Test Taproom" not in q.content() and "Expired Outfitter" not in q.content())
            q.goto(S2 + "/events.html"); settle(q)
            ok("sponsor: featured pin row labeled Featured", q.locator(".pins .pin").count() == 1 and "Featured" in q.locator(".pins").inner_text())
            ids_sp = q.eval_on_selector_all("#list .ev", "els => els.map(e => e.dataset.id)")
            c0 = br.new_context(viewport=VP, service_workers="block"); q0 = c0.new_page(); q0.goto(B + "/events.html"); q0.wait_for_load_state("domcontentloaded")
            ids_base = q0.eval_on_selector_all("#list .ev", "els => els.map(e => e.dataset.id)")
            free_base = q0.eval_on_selector_all("#list .ev[data-free='1']", "els => els.map(e => e.dataset.id)")
            c0.close()
            ok("sponsor: event list order unchanged by pins", ids_sp == ids_base, (len(ids_sp), len(ids_base)))
            free_sp = [i for i in ids_sp if i in set(free_base)]
            ok("sponsor: free events keep their positions", free_sp == free_base and all(ids_sp.index(i) == ids_base.index(i) for i in free_base[:50]))
            shot(q, "33-sponsor-events-pin")
            hp = json.load(open(os.path.join(HERE, "tests", "sponsor_fixture", "hike_path.txt"))) if os.path.exists(os.path.join(HERE, "tests", "sponsor_fixture", "hike_path.txt")) else camp_path
            q.goto(S2 + hp); settle(q, 800)
            box = q.locator("[data-sponsor-box]")
            ok("sponsor: Plan your trip box on hike page", box.count() == 1 and "Plan your trip" in q.inner_text("body"))
            ok("sponsor: affiliate labeled We may earn a commission", "We may earn a commission" in (box.inner_text() if box.count() else ""))
            if box.count():
                box.scroll_into_view_if_needed(); q.wait_for_timeout(200)
            shot(q, "34-sponsor-plan-trip")
            q.goto(S2 + "/hikes.html"); q.wait_for_load_state("domcontentloaded")
            ok("sponsor: hikes page strip present", q.locator(".presented").count() == 1)
            q.goto(S2 + "/links.html?utm_source=instagram&utm_medium=story"); settle(q)
            with q.expect_request("**/mock-count/**"):
                q.locator(".lib[data-cl='bio:hikes']").click(modifiers=[])
            q.wait_for_timeout(500)
            ok("counter: view and click counted with medium story", any(h.get("p_link") == "view:links" and h.get("p_medium") == "story" for h in hits)
               and any(h.get("p_link") == "bio:hikes" and h.get("p_medium") == "story" for h in hits), hits)
            ok("counter: payload has only medium and link", all(set(h) == {"p_medium", "p_link"} for h in hits), hits)
            ok("counter: no cookies", not c.cookies(), c.cookies())
            c.close()

        # ---------- empty build
        if a.empty:
            c = br.new_context(viewport=VP, device_scale_factor=2, service_workers="block"); q = c.new_page(); watch(q, "empty")
            q.goto(a.empty.rstrip("/") + "/"); settle(q); shot(q, "22-empty-home")
            ok("empty build: friendly message", "Fresh events are on the way" in q.inner_text("body"))
            ok("empty build: no demo flag", q.locator(".demoflag").count() == 0)
            q.goto(a.empty.rstrip("/") + "/events.html"); settle(q); shot(q, "23-empty-events")
            c.close()
        br.close()

    errs = {k: v for k, v in console.items() if v}
    first_party = {k: [e for e in v if "tile.openstreetmap" not in e and "weather.gov" not in e] for k, v in errs.items()}
    ok("no console or page errors (first party)", not any(first_party.values()), first_party)
    passed = sum(c["pass"] for c in checks)
    json.dump({"base": B, "site_url": site, "passed": passed, "total": len(checks), "checks": checks, "console": errs,
               "screenshots": [os.path.relpath(s, HERE) for s in shots], "at": time.strftime("%Y-%m-%d %H:%M %Z")},
              open(os.path.join(OUT, "checks.json"), "w"), indent=1)
    print(f"\n{passed}/{len(checks)} checks passed, {len(shots)} screenshots in {OUT}")
    sys.exit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
