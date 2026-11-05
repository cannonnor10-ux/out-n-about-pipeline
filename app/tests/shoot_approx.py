"""Screenshot town-only rings. python3 tests/shoot_approx.py BASE PREFIX"""
import sys
from playwright.sync_api import sync_playwright
base, pre = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome"); pg = b.new_page(viewport={"width": 390, "height": 844})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    osm = []; pg.on("request", lambda r: "openstreetmap.org" in r.url and "/copyright" not in r.url and osm.append(r.url))
    pg.goto(base + "/map.html"); pg.wait_for_timeout(1500)
    pg.click('button[data-mode="events"]'); pg.wait_for_timeout(1000)
    pg.fill("#mq", "drum circle"); pg.wait_for_timeout(2500)
    n = pg.locator("path.approxcircle").count()
    pg.screenshot(path=f"screenshots/locations/{pre}-approx.png")
    bb = pg.locator("path.approxcircle").first.bounding_box()
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + 3); pg.wait_for_timeout(900)
    pg.screenshot(path=f"screenshots/locations/{pre}-approx-popup.png")
    pop = pg.locator(".approxpop").inner_text() if pg.locator(".approxpop").count() else "(no popup)"
    print({"rings": n, "count": pg.inner_text("#mcount"), "popup": pop[:160], "osm_requests": len(osm), "errors": errs})
    b.close()
