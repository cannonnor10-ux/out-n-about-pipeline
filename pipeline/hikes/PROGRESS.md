# Hikes build progress (Nov 4, 2026, MST)
- 11:30 started stage 1 pipeline. NPS key at /workspace/ona/.secrets/env (never print/commit).
- 11:40 raw fetched: nps 796, usfs 878 (hiker-managed named), ugrc 5052 non-motorized named segments; Overpass 406 again so OSM from Geofabrik (osm_extract.py)
- 11:50 nps_api 39 hiking things-to-do in region (key from env); RIDB skipped (no key). elevation.py reads USGS 3DEP 10 m COGs. official.json 6 hikes. Next: build.py merge
- 12:05 build.py ran (9 min, mostly 3DEP reads; cached now). see hikes/data/report.json
- 11:46 pipeline v1 done: dedupe, official matching, road filter. Next: demo state + front end
- 11:57 front end built; tests 76/76 on demo; screenshots/v3
- 12:00 sanity checks added (loop/legacy/NPS-text), review screen /hikes added, demo rebuilt
- 12:01 tests 76/76 pass; deploying. Rollback target: dpl_CgLc9qyVzZ8c2UUrVpfn6SqMY2b9
- 12:20 first deploy died at create step (SSL EOF), uploads done; retrying once with create retries
