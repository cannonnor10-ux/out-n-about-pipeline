# Out N About site

## Live build (Nov 5, 2026, Cannon: "remove all demo talk ... get this ready for the public")
The public site is built with `build.py --public --site-url https://out-n-about-southern-utah.vercel.app`
(with ONA_AUTO_APPROVE=1, after make_demo_state.py and make_demo_hikes.py). It uses the auto-approved copy in
demo-data/ for content but shows no demo banner, no DEMO DATA tag on share images, no "Preview" or "sample" wording,
no sample businesses (old sample saves hidden without deleting device data, no Local tab, no Businesses map tab, /local.html redirects home, no /b/ pages), and lets
search engines index it (robots.txt Allow, no noindex meta, no X-Robots-Tag header in deploy/vercel.json).
`--demo` still builds the old demo with the yellow flag and sample businesses for internal use.
The notes below describe the original demo.


A phone-first, installable demo of the Out N About Southern Utah site. Static files, built by Python, served locally.

## Run it

```bash
cd /workspace/ona/app
./run_demo.sh                       # builds demo-data, builds dist/, serves http://localhost:8090
# or step by step
PY=/workspace/ona/pipeline/.venv/bin/python
$PY scripts/make_demo_state.py      # copy real feed + review state into demo-data/, approve a demo set there
$PY build.py --demo                 # dist/ with the "Demo data" flag
python3 -m http.server 8090 --directory dist
python3 tests/shoot_and_verify.py --empty http://localhost:8091   # 59 headless checks at 390x844
```

Turn demo mode off: build without `--demo`. That reads the real `pipeline/data/events_public.json`
(only events Carrol approved in the review UI), drops the yellow flag and opens robots.txt.

When there is a public URL, rebuild with `--site-url https://that-url` so Open Graph tags, share links and the
QR code point at it (they use http://localhost:8090 today).

## Screens

Home, Events (filters, day strip, quick sheet), Event page, Map (Hikes / Events / Businesses), Hikes list,
Trail page, Saved, Local, Business page (sample), Link in bio, Offline page. Screenshots: `screenshots/v2/`.

## What is real and what is sample

| Part | Source | Status |
|---|---|---|
| Events | Real events from the feeds (Greater Zion, Springdale, Tuacahn, Utah State Parks, Cedar City, Utah Tech, Hurricane) | **Auto-approved (ONA_AUTO_APPROVE=1), human decisions win.** Older note: 167 events in the next 21 days were approved in a copy (`demo-data/`) so there is something to see. Carrol has not approved them. The real review state is unchanged. |
| Event times | Feed times, formatted at build time in each event's zone (Utah MST/MDT, Arizona "MST (Arizona)", Nevada) | Same text in any browser time zone and with JavaScript off |
| Hikes | `/workspace/ona/data.json` | 72 kept, 17 dropped as outside the service area (Moab 7, Grand Canyon Village 3, Torrey 3, Payson 2, Hanksville 2). Trail facts are not fact-checked yet; pages say so. |
| Weather and alerts | National Weather Service, api.weather.gov (no key) | Real. Snapshot at build time (3 h cache) and live refresh in the browser, both labeled with the fetch time. Falls back to a weather.gov link. |
| Businesses and perks | `sample-data/businesses.json` | **Samples.** Every name starts with "Sample", pins sit near town centers, pages say "not a real place". |
| Map tiles | OpenStreetMap public tiles | **Demo only.** Labeled on the map. Production needs a paid or self-hosted tile provider. |
| Share images | Rendered per event (story 1080x1920, post 1080x1350) | Real event text; carry a DEMO DATA tag in demo builds |
| Saved lists, badges, checklists | localStorage on the phone | Works offline, no account. No sync between devices yet. |

## Event illustrations follow the time of day

Each event gets one of three red rock scenes, picked at build time (no swap in the browser):

| Event starts (local time) | Scene |
|---|---|
| All-day events | Day |
| Before sunset minus 2 hours (mornings included) | Day |
| From sunset minus 2 hours to sunset plus 20 minutes | Sunset (warm coral glow) |
| Sunset plus 20 minutes or later | Night (moon and stars) |

Sunset is the real one for the event's date, computed with `astral` at the event's own coordinates, else its
town center, else St. George. Times use the event's zone (Arizona events use America/Phoenix). The same scene
is used on event cards, event pages, Home featured cards and both Instagram images. Code: `lib/timeofday.py`.
Edge case: an event before sunrise (for example a 6 AM race in winter) still gets the day scene, as agreed.

## Features

- Map: Hikes / Events / Businesses toggle, cluster pins, filter chips (difficulty, kid friendly, dogs, under 2 mi;
  today, this weekend, free; business type), search, peek card with Directions and details, locate me, `#hikes` `#events` `#biz` links.
  Only 30 of 167 demo events have coordinates (feeds without geo), so the Events map shows 30.
- Every event, trail and business has its own URL (`/e/<slug>/`, `/t/<slug>/`, `/b/<slug>/`) with Open Graph tags.
  Share buttons share the Out N About page; the source page stays under "Original".
- Add to calendar (.ics) on events and on saved events.
- Saved: Want to do, This weekend, Done, plus 6 badges.
- Link in bio page with a QR code made by `segno` that decodes to the site URL (checked with OpenCV).
- PWA: manifest, icons from the logo, favicon, service worker (offline shell, network-first pages, cached visits;
  map tiles and NWS are never cached), sitemap.xml, robots.txt.

## Opening it on a phone

The box has a private address (172.30.0.2), so a phone cannot reach port 8090 directly. Quick tunnels were checked:
cloudflared is not installed, there is no ssh client (so localhost.run and serveo are out), and localtunnel would need an npm
install. Per the rules none was installed. Options, each needs Cannon's OK:
1. Deploy `dist/` to a static host (Vercel, Netlify or Cloudflare Pages). Needs an account. Rebuild with `--site-url` first.
2. Approve installing cloudflared on the box for a temporary `trycloudflare.com` link (no account, link dies when stopped).
3. Copy `dist/` to his own computer and run `python3 -m http.server 8090 --directory dist`, then open `http://<computer-LAN-IP>:8090` on a phone on the same Wi-Fi (service worker offline mode needs HTTPS or localhost, the rest works).

## Known gaps

- Events need real approvals by Carrol in the review UI (`pipeline/review_ui`). Real approved count is 0 today.
- NWS contact: set `ONA_NWS_CONTACT=email` before production so the User-Agent carries a real contact.
- Map tiles: choose a production provider (MapTiler, Stadia, Mapbox, or self-hosted).
- Businesses, perks and sponsored placement are samples; real partners come later.
- NPS data (alerts, closures) needs a free NPS API key; not used.
- Hike data needs fact-checking; water and cell signal are "not in our data yet".
- Only 18% of events have map coordinates; geocoding venues would add more pins (would need a geocoder and its terms).
- Email signup, "Submit your event", and sync between devices are placeholders.
- Instagram does not accept direct web posting. The Instagram button opens the phone share sheet with the image
  (on phones that support file sharing) or downloads it.
- The feed fix that strips HTML from location fields (one Cedar City event) applies from the next pipeline run;
  the app build cleans it already.

## Demo auto-approve switch
`ONA_DEMO_AUTO_APPROVE=1 $PY scripts/make_demo_state.py && ONA_DEMO_AUTO_APPROVE=1 $PY scripts/make_demo_hikes.py` approves, in demo-data/ only, every pending item that passes the holds (hidden, unresolved location flags, duplicates, content check), as mode "auto_demo". Carrol has not reviewed these; human decisions always win. Report: demo-data/auto_approve_report.json. Unset the variable and rerun to turn it off.
