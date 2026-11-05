# Out N About: Hikes Plan (Phase 1, research only)

Status: research and prototype done Nov 4, 2026. No site or live data changes made.
Prototype code and raw outputs: /workspace/ona/hikes_proto/ (osm_hikes.py, elev.py, arc.py,
osm_utah.json, osm_arizona.json, osm_nevada.json, sample20.json, known_compare.json).
Region box used: 36.15 to 39.9 N, -114.7 to -109.0 W (tightened Nov 5, 2026: south of Payson, AZ strip + Page + North Rim, NV to Mesquite/Overton/Moapa; was 34.9 to 40.06 N). See hikes/region.py.
Note: Sedona (34.87 N) sits just south of this box; widen to 34.7 if Sedona/Oak Creek is wanted.

## 1. Audit of current data (data.json, 89 trails; 72 trail pages in app/dist/t)

Filled on all 89: name, description, difficulty, distance_miles, elevation_gain_ft, trail_type,
trailhead lat/lon, dog and kid flags, fee and permit fields, safety_notes, source_name.
Partial: trailhead_address 51, directions_notes 55, best_time 56, best_seasons 70, source_url 53.
Empty on all: cover_image_url, tags, highlights_list.
Missing entirely: route geometry, GPX, elevation profile, photos, water, shade, cell coverage.

Accuracy concerns:
- Provenance is unclear and several records look generated. Example: "Anasazi Valley Trail
  (Tempiute Petroglyphs)" listed in Santa Clara with source_name "Washington County Parks" but an
  sgcity URL. 36 records have no source_url at all.
- Distance and gain have no recorded source, so none can be called verified today.
- Recommendation: treat all 89 as "unverified" until matched to an official or OSM record (Phase 2).

## 2. Sources (tested Nov 4, real counts inside the region box)

| Source | What it gives | License | Real count | Use |
|---|---|---|---|---|
| OpenStreetMap (Geofabrik extracts, pyosmium) | Route lines, names, trailheads, some sac_scale/surface | ODbL: attribution "(c) OpenStreetMap contributors", share-alike on the derived database | 408 named hiking/foot route relations (UT 202, AZ 197, NV 9); 2,487 named path groups 0.5 km+ (UT 1,788, AZ 529, NV 170); 583 trailhead nodes; 2,304 distinct named hikes after name dedupe | Primary geometry |
| USFS EDW TrailNFSPublish | Official NFS trail lines, managed uses | US Gov, public domain | 3,156 segments; 629 distinct named hiker-managed trails | Geometry and official names on forest land |
| UGRC TrailsAndPathways (Utah) | Statewide trail lines, some difficulty, source agency | Utah open data (free, cite UGRC) | 19,840 segments; 4,710 distinct name+county multiuse/pedestrian trails in south-half counties; 2,077 non-motorized | Best Utah coverage; difficulty partly filled (1,675 Beginner, 1,775 Intermediate, 122 Advanced, rest null) |
| NPS Public Trails (ArcGIS) | Official park trail lines | US Gov, public domain | 805 features in box (502 earlier, worked on retry) | Geometry for Zion, Bryce, Capitol Reef, Arches, Canyonlands, Grand Canyon, etc. |
| NPS pages / visitor guides | Official distance, gain, permits | Public domain text facts | Used for comparison | Preferred official figures |
| BLM GTLF | Trails | Public domain | Public layer is motorized only | Not useful for hikes; use BLM recreation pages for facts |
| NPS API, RIDB (recreation.gov) | Park alerts, things-to-do, facilities, campgrounds | Public domain, free key required | Not tested (no keys created, per rules) | Phase 3, needs Cannon to approve free keys |
| Wikidata / Wikipedia | Notable trail descriptions, images via Commons | Wikidata CC0; Wikipedia CC BY-SA; Commons per image | Not counted | Optional photos and blurbs with attribution |
| USGS 3DEP 10 m (via OpenTopoData ned10m, or self-hosted) | Elevation | Public domain | Works; public API about 1 req/s, 1,000/day, 100 pts per req | Elevation profile and gain |
| AZ / NV state data | AZ State Parks, NV State Parks trail layers | Varies, mostly public | Not counted yet | Phase 2 check |

Not usable: AllTrails, Hiking Project / MTB Project (onX), Gaia GPS, Strava, Komoot, Outdooractive.
Their terms forbid scraping, copying or reusing their trail data, descriptions, photos and GPX.
We may link to them only as ordinary outbound links, nothing copied.

Directions: link out to Google Maps and Apple Maps with the trailhead coordinates
(https://www.google.com/maps/dir/?api=1&destination=LAT,LON and https://maps.apple.com/?daddr=LAT,LON),
plus our own short "getting there" text (road type, 4WD/high clearance, parking). No routing API needed.

Map tiles: do not use tile.openstreetmap.org for production (OSMF tile policy). Options:
Protomaps PMTiles self-hosted on Vercel/R2 (OSM data, ODbL attribution, free, one file, works offline),
OpenFreeMap (free hosted vector tiles), USGS National Map topo tiles (public domain, good topo look).
Offline: PWA that caches the hike page, GPX and a small PMTiles extract per hike.

## 3. Prototype results

Known hikes, computed from OSM + 3DEP vs official:

| Hike | Calc mi | Official mi | Calc ascent ft | Elevation range ft | Official ft |
|---|---|---|---|---|---|
| Angels Landing | 4.47 | 5.4 | 1,867 | 1,496 | 1,488 |
| Watchman | 1.77 | 3.3 | 733 | 496 | 368 |
| Delicate Arch | 3.17 | 3.0 | 665 | 574 | 538 |
| Hickman Bridge | 2.03 | 1.8 | 644 | 400 | 400 |
| Navajo Loop | 1.35 | 1.3 | 626 | 519 | 515 |
| Lower Calf Creek | 5.74 | 6.0 | 939 | 235 | n/a |

Findings:
- Distance is within about 4 to 13% when the OSM line is whole. It fails when the relation starts
  elsewhere (Angels Landing) or is broken in parts (Watchman).
- Summed ascent overstates by 20 to 60% (10 m DEM noise on cliffs and canyons).
- Elevation range (high minus low) matches the official figure closely (Angels 1,496 vs 1,488,
  Hickman 400 vs 400, Navajo 519 vs 515). Publish "elevation change" from range; show total ascent
  only after smoothing, labelled "estimated".
- Always prefer the official figure when one exists, and record which number we show.

Sample of 20 random complete Utah OSM relations (1 to 25 km), sample20.json: lengths 0.66 to 8.61 mi,
elevation range 46 to 1,799 ft. 16 of 20 merged into a single line; 4 were fragmented (2 to 8 parts,
e.g. Meditation Rock 8 parts). Some lines are only part of the real hike (Northgate Peaks shows 1.11 mi,
which looks one-way or partial). So computed numbers need a review step before publishing.

## 4. Data model (hikes table)

id, slug, name, alt_names, region, nearest_town, land_manager (NPS/USFS/BLM/State/City),
geometry (GeoJSON LineString/MultiLineString), trailhead {lat, lon, name, osm_id},
distance_mi {value, kind: round_trip|one_way|loop, source, verified},
elevation_change_ft {value, source}, ascent_ft {value, method, estimated},
min_elev_ft, max_elev_ft, elevation_profile [dist, elev] (100 to 200 points),
difficulty {value, source}, route_type, surface, permit_required, fee, permit_url,
dogs_allowed, kid_friendly, best_seasons, hazards (flash flood, exposure, heat), water, shade,
getting_there_text, road_access (paved, graded, 4WD), official_url, photos [{url, credit, license}],
sources [{name, url, license, fetched_at, record_id}], status (draft|pending|approved|hidden),
reviewed_by, reviewed_at, flags [].
Every fact keeps its source; anything without one is shown as "unverified" or not shown.

## 5. Quality bar

Publishable (auto-candidate, still needs approval):
- Named, single merged line or clean loop, 0.5 to 40 mi, trailhead within 300 m of the line start,
  land manager known, matched to at least one official layer (NPS, USFS, UGRC) by name and overlap.
Hidden until fixed:
- Fragmented (3+ parts), no trailhead, name conflict between sources, length off more than 20% from an
  official figure, private land, closed/decommissioned tags, or motorized-only.
Display rules: official numbers shown plainly; computed numbers shown with "estimated".

## 6. Review step

Pipeline writes candidates to the existing review queue (same NO_BULK_APPROVE guard as events).
Cannon or Carrol approves each hike, or approves a batch only for official-sourced ones.
Review screen shows map line, profile, sources side by side, and flags. Unverified fields stay flagged
on the live page until a reviewer confirms them. The current 89 trails enter as "unverified".

## 7. Page and map design

- Map: route line on topo base, trailhead pin, start/end markers, fit to bounds.
- Elevation profile chart under the map (hover syncs with map dot).
- Stats bar: distance, elevation change, est. ascent, difficulty, route type, est. time.
- Directions buttons (Google, Apple) plus "getting there" text and road access.
- GPX download (generated from our geometry, ODbL attribution in the file).
- Weather: NWS api.weather.gov forecast at the trailhead (public domain, no key), heat and flash flood alerts.
- Nearby events: events within 25 mi in the next 14 days (reuse the events data).
- Tags: kid friendly, dogs, season, water, shade, permit, slot canyon.
- List page filters: town/region, distance, difficulty, dogs, kids, season, permit, near me.
- Saved hikes (local storage, no account), offline save (PWA).
- Credits block: OSM, USGS, NPS/USFS/UGRC as applicable.

## 8. Phases and effort

1. Phase 2, ingest (3 to 4 days): OSM + NPS + USFS + UGRC fetchers, merge and match, elevation via
   self-hosted or rate-limited 3DEP, smoothing, quality flags, review queue. Match the existing 89.
2. Phase 3, pages and map (4 to 5 days): hike page, profile, GPX, directions, PMTiles base map, filters.
3. Phase 4, enrich (2 to 3 days): NWS weather, nearby events, AZ/NV state layers, Wikidata photos;
   NPS API/RIDB if Cannon approves free keys.
4. Phase 5, review and launch (ongoing): Cannon/Carrol approve in batches, start with official-sourced
   hikes near St. George, Zion, Bryce, Cedar City.

## 9. Recommendation

Build on OSM geometry (ODbL) cross-checked with public-domain NPS, USFS and UGRC layers, with USGS 3DEP
elevation. Realistic first launch: several hundred approved hikes, growing past 1,000 as review
continues (2,304 distinct named OSM candidates; 4,710 UGRC Utah trails). Show official figures where
they exist, label computed ones "estimated", use elevation range rather than raw summed ascent, and link
out for directions. Do not use AllTrails or similar.

## Progress notes
- 11:05 audit of data.json done (89 trails, see section 1 when written). Overpass and NPS trail service
  returned 406/502 on first tries; retrying later.
- 11:20 counts so far (bbox 34.9..40.06 N, -114.7..-109.0 W): USFS EDW trails 3,156 segments / 629 distinct named
  hiker-managed trails; UGRC TrailsAndPathways 19,840 segments, 2,077 distinct named non-motorized (name, county)
  in the south-half counties; BLM GTLF public layer is motorized routes only (not usable for hikes);
  OpenTopoData ned10m elevation API works. Overpass public servers failed (406/502/504) so OSM is processed
  from Geofabrik extracts in /workspace/ona/hikes_proto/ instead. NPS trails service returned 502 (retry).
- 11:35 OSM Utah extract processed: 202 named hiking/foot route relations with geometry, 2,374 named path
  groups (1,788 at least 0.5 km), 468 trailhead nodes. Official figures collected for comparison
  (NPS/BLM pages): Angels Landing, Watchman, Delicate Arch, Hickman Bridge, Navajo Loop, Lower Calf Creek.
- 11:55 MST Full plan written. AZ/NV processed, NPS count 805, sample of 20 done.
