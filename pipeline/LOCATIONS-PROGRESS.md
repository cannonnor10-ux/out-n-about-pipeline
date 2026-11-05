# Event locations progress (Nov 4, 2026, MST)

## Root cause of "Movie Meetup at Sand Hollow pinned in Santa Clara"
- The app had no fallback: events without lat/lon were simply left off the map (app/build.py page_map), so only 273 of 1329 events could ever show.
- The Movie Meetup that showed is the utah-state-parks copy. That feed sends 37.136744, -113.644685 for "Sand Hollow State Park" (6 events). That point is in Santa Clara, about 22 km west of the park entrance. Nothing checked feed coordinates, and dedupe only filled lat/lon when empty, so the bad point won.
- The greater-zion copy had the right street address (3351 S Sand Hollow Rd, Hurricane) but no coordinates.

## What changed
- New `ona_pipeline/geocode.py`: priority source coords (checked) > merged duplicate > venue gazetteer > street address (US Census, then Nominatim at <=1 req/s with a User-Agent) > town centroid (stored as approx_lat/approx_lon only). Sets `location_quality` (exact, address, town_only, none), `location_source`, `location_flags`. Rejects coords outside the coverage box, more than 25 km from the stated town, or more than 3 km from a verified venue. Cache: `data/geocode_cache.json`. Standalone: `python -m ona_pipeline.geocode [--offline]`.
- `data/venue_gazetteer.json` (seeded by `python -m ona_pipeline.seed_gazetteer`; verified only when two independent sources agree within 2 km) and `data/venue_gazetteer_hand.json` (14 hand-checked venues incl. Sand Hollow, Snow Canyon, the 5 county library branches, Utah Tech venues).
- `run.py` runs locate before dedupe (`--offline-geocode` option) and writes `data/locations_report.{md,json}`; `dedupe.py` keeps the better location when merging.
- App: `lib/data.py` drops coords for town_only/none, `build.py` event page says "Location approximate", map count says how many town-only events are list-only (`src/assets/map.js`).
- Backups of pre-change data: `data/backup-locations/`. App backups: /tmp/build.py.bak, /tmp/data.py.bak, /tmp/map.js.bak.

## Counts (pipeline/data/events.json, 1329 events)
- Before: 273 with coords (unchecked), 1056 none.
- After: exact 900, address 337, town_only 92, none 0. 2 venues flagged suspicious (see data/locations_report.md).
- Demo build: before 77 events pinned; after 288 of 318 pinned, 30 town-only.

## Checks
- Movie Meetup (both dates) now 37.11182, -113.392611 (Sand Hollow Rd, next to the reservoir). Screenshots: app/screenshots/locations/before-map.png, after-map.png.
- 15:40 MST: Nature Hills Farm confirmed and hand-added; town-only rings added to the map; deployed (see LAUNCH-PROGRESS.md).
- tests/shoot_and_verify.py: 86/86 passed. Not deployed.
