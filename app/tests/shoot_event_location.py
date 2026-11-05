"""Before/after screenshot of one event on the map.  python3 tests/shoot_event_location.py BASE OUTNAME [query]"""
import sys, os
from playwright.sync_api import sync_playwright
base, name = sys.argv[1], sys.argv[2]
q = sys.argv[3] if len(sys.argv) > 3 else "Movie Meetup"
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots", "locations")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.goto(base + "/map.html"); pg.wait_for_timeout(1500)
    pg.click('button[data-mode="events"]'); pg.wait_for_timeout(800)
    pg.fill("#mq", q); pg.wait_for_timeout(2500)
    pg.screenshot(path=os.path.join(out, name + "-map.png"))
    print(pg.inner_text("#mcount"))
    pins = pg.locator(".leaflet-marker-icon")
    if pins.count():
        pins.first.click(); pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(out, name + "-peek.png"))
        print(pg.inner_text("#peek")[:200])
    b.close()
