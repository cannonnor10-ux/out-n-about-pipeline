# Launch-readiness progress (Nov 4, 2026, MST)
- 13:46 started: RIDB, tiles, review login, sponsors
- 13:46 found box restored ~12:21: pipeline/.venv and app/dist missing; recreating venv
- 13:51 RIDB: 130 campgrounds in region, 125 near hikes with campsite counts; camping.json + camping_review_state.json (130 pending real); demo approves all; 'Nearby camping' on hike pages
- 13:53 tiles: Protomaps build 20261104 extracted to /workspace/ona/tiles/region-z13.pmtiles (70 MB, z0-13, overzoom to 17), served at /tiles/region.pmtiles, protomaps-leaflet 5.1.0 vendored (BSD), OSM demo tiles only as fallback; range server tests/serve.py

## Stage 3: review login (code done, tested with a mock)
- supabase/schema.sql (reviewers allowlist, append-only review_decisions, review_latest view, RLS).
- review_ui/auth.py: magic-link login, allowlist, 8 h signed session, noindex/no-store headers, sign out. Modes: supabase, local-dev (127.0.0.1 only), locked (nothing opens).
- app.py refuses to bind a public host unless supabase mode is on. Decisions push to Supabase with the reviewer email; `python -m ona_pipeline.review_store pull` applies them.
- tests/mock_supabase.py + tests/test_review_login.py: 18/18 pass (redirects, allowlist, forged token, shared-store write, sign out, public-host refusal, locked mode). Real review states untouched.
- Needs from Cannon/user: Supabase free project (sign-up via pivottrue@mail.grokbot.com or Cannon's account, not created yet), URL + anon + service keys into .secrets/env, run schema.sql, reviewer emails, REVIEW_SECRET, and where to host the review UI (its URL becomes the auth redirect).

## Raw hike data after the box restore (rechecked 14:05 MST)
- Correction: nothing was deleted. hikes/raw has osm.json, usfs.json, ugrc.json, nps.json, nps_api.json, elev_cache.json, all with mtime 12:21:56 MST (the restore time), and the three Geofabrik pbfs are in hikes_proto/ (symlinked from raw/pbf). My earlier "missing" note came from a listing taken while the restore was still writing files. Only pipeline/.venv and app/dist were truly gone (both rebuilt).
- One-command refetch: `pipeline/hikes/refetch.sh` (ArcGIS NPS/USFS/UGRC, NPS API + RIDB with keys sourced from .secrets/env, OSM from local pbfs, hikes.build, camping fetch+build). Add `--download` to re-pull the ~600 MB pbfs. Not run (not needed, data present; about 10+ min).

## Stage 4: link-in-bio tracking and sponsors (done, local only, not deployed)
- Tagged Instagram links (paste these, all go to the bio page):
  - bio:   https://out-n-about-southern-utah.vercel.app/links.html?utm_source=instagram&utm_medium=bio
  - story: https://out-n-about-southern-utah.vercel.app/links.html?utm_source=instagram&utm_medium=story
  - reel:  https://out-n-about-southern-utah.vercel.app/links.html?utm_source=instagram&utm_medium=reel
- Click counts: cookie-free, self-run, free. app.js posts {medium, link id} to a Supabase RPC `count_click` (schema.sql) only when the build sets ONA_COUNT_URL/ONA_COUNT_KEY; unset means no counting code runs. Daily totals only: no IP, cookie, storage, referrer or visitor id. Anon can only call the function; reviewers read the table. Needs the same free Supabase project as login.
- Sponsors: ona_pipeline/sponsors.py (records, review state, never-accept check, public file). Kinds/labels: sponsored "Sponsored", featured "Featured", affiliate "We may earn a commission". Start/end dates, re-checked at build. Placements: presented_by:home|events|hikes, event_pin:<id>, plan_trip (optional towns).
- Never-accept check blocks approval (UI button disabled, CLI raises) and the build drops any record that fails even if hand-added to the public file. Tested: restaurant serving beer/wine OK, salad bar OK, bar & grill OK; bar, nightclub, brewery, wine bar, happy hour, CBD, dispensary, adult party rejected.
- Featured pins sit in their own labeled row (max 2); the event list keeps its date order, so free events never move down (test compares with the no-sponsor build).
- Sponsor links: rel="sponsored noopener" and utm_source=outnabout tags.
- Review UI: /sponsors tab (list, problems, approve/reject/reset, add form; login guarded). Real sponsors.json is empty, so every slot is absent from the site.
- Tests: shoot_and_verify.py 101/101 (adds camping, own tiles with 0 OSM tile requests, empty sponsor slots, bio click ids, no cookies, sponsor test build via tests/make_sponsor_build.py on dist-sponsored, mock counter). Login test 19/19. Screenshots: app/screenshots/v4 (32). Not deployed, waiting on confirmation.

## Deploy (14:40 MST)
- dpl_Gjc4y1AJkCdV1ZsEKDkL2VnNCvLc READY at https://out-n-about-southern-utah.vercel.app after 101/101 + 19/19. First run lost 2 uploads to a network error; one retry finished. Rollback: dpl_684Z1Sb8PWe5NvwQwXiJzrX3ahAu.
- Live: PMTiles 206 range OK, map and hike pages 4 own tile requests and 0 OSM, camping renders, sponsor slots 0, no counter attribute, no cookies, no page errors, demo bar on, review routes 404, 0 secrets in dist/deploy.

## Event locations deploy (about 15:45 MST, Nov 4)
- Added: location step (see LOCATIONS-PROGRESS.md); town-only events drawn as faint dashed rings (circleMarker, popup "Approximate location, town only"), never pins; event page note kept. Nature Hills Farm confirmed (4326 N 2100 E, farm site + agritourism.utah.gov + visitcedarcity.com) and added to venue_gazetteer_hand.json.
- Pre-deploy: built with --demo --site-url https://out-n-about-southern-utah.vercel.app; shoot_and_verify.py --empty 88/88; 0 secret values in dist; no review/login files; demo bar on.
- dpl_HSsPKwvjbqRq7tpBwGKYTvGsT1MV READY (upload succeeded first try). Rollback: dpl_Gjc4y1AJkCdV1ZsEKDkL2VnNCvLc.
- Live: Movie Meetup at 37.11182,-113.392611 (Sand Hollow); 30 town-only events in 8 rings, popup OK; 0 OSM tile requests, PMTiles 206; review/login/admin 404; no cookies; no page errors. Screenshot app/screenshots/locations/live-map.png, live-approx-popup.png.

## Review site auth fix redeploy (22:06 MST, Nov 4)
- auth.py: OTP redirect_to now a query param (magic links return to /auth/callback). Uploaded with box token (review-tools/upload_review.py), deployment created via Vercel connector.
- dpl_GTkXM3qERNnYxgNhtUW2SdoDsASK READY, aliased out-n-about-review.vercel.app. Rollback: dpl_6JUr2A3xzu6nTDJC9Aa7R9q39B1V.
- Logged out: / /hikes /sponsors /bundle/data/events.json /bundle/review_ui/auth.py /api/index.py /vercel.json all 302 /login; POST /decide 401; healthz mode=supabase. No login email sent.

## Live events run + click counter deploy (22:00-22:55 MST, Nov 4)
- Backup: pipeline/data/backups/20261104-2159/. Live run (./run.sh) EXIT 0: 1328 events (1148 visible), 318 in next 14 days, 0 broken links, 0 source failures (newsletters source had 0 items).
- Locations (final, after merge): exact 896, address 335, town_only 97, none 0. Geocoder calls: census 7, nominatim 7.
  All coords inside COVERAGE_BBOX (lat 36.80-38.58, lon -114.10 to -109.54). 156 merged events; 11 took the duplicate's better location (7 exact, 4 address).
  Flags: 10 feed coords rejected (32/49/175 km from stated town), 1 geocode rejected (49 km). Venue strings to clean up: Kanab library note text, Thunder Junction park (9 town-only).
- Demo: 322 events (287 with coords), 1186 hikes. Built with ONA_COUNT_URL/ONA_COUNT_KEY (publishable key only; service key, REVIEW_SECRET, NPS, RIDB, Vercel token: 0 hits in dist).
- shoot_and_verify 86/86 local (installed opencv-python-headless into venv for the QR check) and 86/86 against live.
- Real counter test (review-tools/counter_test.py): local and live, links.html?utm_medium=reel view + bio:featured click each +1 via count_click, 0 cookies; rows restored. Test-suite view rows (bio, direct view:links on Nov 4) also deleted; click_counts now empty.
- Public: dpl_4BaDaT4wphY2R2dREegYyBAZyCk3 READY. Rollback: dpl_HSsPKwvjbqRq7tpBwGKYTvGsT1MV. Live 200 on / events map links, PMTiles 206, /review /login 404.
- Review site fresh data: dpl_EzmuESzPS2ELNQAdTEduokcsBZdY READY (keeps auth.py redirect_to fix). Rollback: dpl_GTkXM3qERNnYxgNhtUW2SdoDsASK. Logged-out paths 302 /login, /decide 401, noindex + no-store.

## Demo auto-approve (Nov 4-5, 22:50 to 00:20 MST)
- Cannon (t48u): "can we just auto approve everything for now?" Added DEMO-ONLY switch ONA_DEMO_AUTO_APPROVE=1 (app/scripts/demo_auto_approve.py, used by make_demo_state.py and make_demo_hikes.py). Writes only app/demo-data/ copies; real review_state files and Supabase review_decisions are never written by it.
- Auto items get status approved + mode "auto_demo" + note "Carrol has NOT reviewed this". Pages say "Auto-approved for the demo, not reviewed by Out N About yet". review_mode carried by ona_pipeline/review.py and hikes/review.py; any human decision (CLI, review screen, Supabase pull) drops mode and wins. Before running, pulled Supabase: 3 human event approvals kept as human.
- Held back (app/demo-data/auto_approve_report.json): events 190 = 180 hidden by default (civic meetings, office closures), 3 unresolved rejected locations (2 Green River town-only, Grand Re-Opening Sevier), 5 duplicates (3 Farm Fall Festival, Fear Alchemy, Chess Club), 2 content-check holds for a person (US Marine Corps 251st Birthday: 'casino'; Butch Cassidy 10K/5K: 'poker'). Location flags fixed by a hand-checked venue (Sand Hollow, Nature Hills Farm) were not held. Hikes 1916 = all hidden_by_default (too short 859, broken route 331, duplicate 330, road/connector 205, open loop 71, low quality 54, legacy only 21, long route 13, length conflicts and partial lines rest) + 1 name check ("Poker"). Labels and caveats unchanged.
- Counts: events 322 -> 1138 (1080 with coords), hikes 1186 -> 2790. Built with --demo --site-url and ONA_COUNT_URL=<supabase>/rest/v1/rpc/count_click (first build used the bare URL by mistake, caught by tests, rebuilt).
- Test tweak: the "7 PM+ = night" scene check now skips daylight-time (MDT) rows, since summer sunset is after 8 PM (scene logic unchanged).
- shoot_and_verify 88/88 local and 88/88 live. counter_test live: +1 view and +1 click, 0 cookies, cleanup ok. Live 200 on / events map hikes links; /review /login 404. 0 secret values in dist.
- deploy_vercel.py: ONA_SKIP_STAGE=1 reuses deploy/ (added for resumed uploads). First upload run stalled and was restarted.
- Public: dpl_9y1sKJEN52Gv9Q2ogvLABMbLeVvV READY. Rollback: dpl_4BaDaT4wphY2R2dREegYyBAZyCk3.
- Review site not redeployed: its data (real pending state) did not change.
- Turn off: rebuild without ONA_DEMO_AUTO_APPROVE (run make_demo_state.py + make_demo_hikes.py, then build.py --demo ...), or roll back to the id above.

## Hikes region tightened (Nov 5, 00:36 to 00:55 MST)
- Cannon approved. hikes/region.py now 36.15 to 39.9 N, -114.7 to -109.0 W; Nevada (west of -114.05) only up to 37.0 N. Was 34.9 to 40.06 N. North edge just south of Payson (40.04) and Santaquin (39.97); south edge keeps Page, Lake Powell, Arizona Strip, Kaibab/Navajo strip, North Rim (36.2); drops Tusayan/South Rim, Flagstaff, Sedona and south. HIKES-PLAN.md updated.
- hikes/build.py: a route is kept only if at least half its mapped points are inside (was any point), so South Rim routes that dip north are dropped. Rebuilt from raw (no refetch). Backup: pipeline/data/backups/hikes-pre-region/.
- hikes.json 4706 -> 3783 records; visible 2799 -> 2309 (18 new ids from re-split routes). Dropped visible: Flagstaff 306, Payson 45, Tusayan 43, Santaquin 35, Overton (Lake Mead south part) 33, Helper 23, Mexican Hat 2, Mesquite 2, Price 1. 8 kept routes have a trailhead just outside but most of the line inside (Santaquin 3, Tusayan 2, Payson 2, Overton 1).
- Demo (ONA_DEMO_AUTO_APPROVE=1): hikes 2790 -> 2309. Events untouched (1135 now, past dates dropping off). Review site untouched.
- shoot_and_verify 88/88 local and 88/88 live. 0 secret values in dist. Dropped hike pages now 404 (e.g. /h/sunset-cemetery-trail/).
- Public: dpl_DhBSFd7WYWmmZ9DnxsFYzpSMUF8n READY. Rollback: dpl_9y1sKJEN52Gv9Q2ogvLABMbLeVvV.
- click_counts: cleared 2 rows created by the live test run (view:links direct 4, bio 2, Nov 5); table empty.

## Weekly schedule (Nov 5, 00:55 MST): first attempt blocked (superseded below)
- Draft workflow pipeline/deploy-examples/github-actions-weekly.yml, cron 17 13 * * 0 (Sun 6:17 AM MST / 7:17 AM MDT).
- Blocked: cursor-github connector has no create-repo, push/contents, Actions-secrets or workflow_dispatch tools; gh CLI not logged in. No repo created, nothing pushed, no secrets stored, no deploy.
- Options for Cannon: (a) create private repo cannonnor10-ux/out-n-about-pipeline and add the 7 Actions secrets himself (I push code via a fine-grained token he provides for that repo only), or (b) approve gh CLI login on the box with the vault GitHub account (device code he approves).

## Weekly schedule installed (Nov 5, 01:00 to 02:30 MST)
- Private repo https://github.com/cannonnor10-ux/out-n-about-pipeline (gh CLI as cannonnor10-ux). Old out-n-about-southern-utah repo untouched. 93 MB, largest file tiles/region-z13.pmtiles 70 MB. Excluded: .secrets, venvs, backups, hikes/raw except ridb.json, app/dist*, app/cache, screenshots, demo-data. Secret scan of repo: 0 hits.
- Workflow .github/workflows/weekly-events.yml: cron "17 13 * * 0" (Sun 6:17 AM MST / 7:17 AM MDT) + workflow_dispatch. Deploy step runs only after shoot_and_verify passes every check and a dist secret scan passes.
- Actions secrets (gh secret set, values piped from files/env): NPS_API_KEY, RIDB_API_KEY, SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY (pulls human decisions), VERCEL_TOKEN.
- Run 41991376761: failed at demo build (hike share fonts missing on runner). Fix: OFL Fraunces/Inter in app/fonts, hikes.py falls back to them (box copy patched too).
- Run 41994911334: failed at demo build (app/cache/hikeimg missing). Fix: workflow mkdir. That run also showed GitHub runner IPs are blocked or limited by greater-zion (403), santa-clara (403), page-chamber (429) and cedar-city (timeout); its committed events.json had lost those sources.
- Fix: run.py now keeps the last good upcoming events of a failed source (carried_over: true, noted in report.md). Tested on a data copy. Repo data restored from the box copy (Nov 4 live run).
- Run 41999347405 (workflow_dispatch, 09:04 to 09:43 UTC = 02:04 to 02:43 MST, about 40 min): SUCCESS. greater-zion 403, santa-clara 403, page-chamber 429 failed from the runner; carry-over kept 456 of their upcoming events (cedar-city worked this time). Pipeline 1330 events (1150 visible); demo 1141 events (box copy 1135) and 2309 hikes; shoot_and_verify 88/88; dist secret scan passed.
- Public: dpl_8pm31KhRaSnGRnUrpc5eiZ1X1k13 READY (deployed by Actions). Rollback: dpl_DhBSFd7WYWmmZ9DnxsFYzpSMUF8n. Live 200 on / events map hikes links, PMTiles 206, counter attribute present, 1141 events.
- Added after the run (not yet exercised by a run): event count guard, no deploy if visible events < 80% of the previous run. YAML validated.
- Known limits: carried-over events for blocked sources go stale (no new Greater Zion, Santa Clara, Page events from Actions). First run without image cache took ~17 min of image rendering; cache now saved.
- Vercel project out-n-about-southern-utah is still git-linked to github cannonnor10-ux/out-n-about-southern-utah (branch main). Not changed.

## Go-live build (Nov 5, 2026)
- Demo talk removed from the public site: Preview banner, DEMO DATA tag on event and hike share images, "Demo approval" labels, "(sample)" bio link, sample business pages, Local tab, Businesses map tab, "fact-checked before launch" and "after launch" lines, robots noindex (meta, robots.txt, X-Robots-Tag).
- Still needs Cannon: custom domain, Resend domain DNS so Carrol's sign-in email can be delivered, a limited Vercel token, trail fact-check, Vercel Pro before paid sponsors.
