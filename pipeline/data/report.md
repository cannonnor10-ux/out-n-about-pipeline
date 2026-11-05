# Out N About events pipeline report

Generated: 2026-11-05T09:21:17+00:00 (run took 969.6s)

## Totals

- Normalized from feeds: 1000
- After area and date filters: 880 (dropped: {'past': 9, 'outside_area': 107, 'no_location': 4})
- After dedupe: 1330 (6 duplicates merged)
- Visible by default: 1150; civic meetings hidden: 180
- Review status: {'approved': 1, 'pending': 1329}; approved and public: 1
- Upcoming in next 14 days: 226 total, 205 visible, 21 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://events.greaterzion.com/events/?ical=1 (kept 374 earlier events) |
| tuacahn | json | 292 | 292 | 292 | 292 | 0 | 0 | ok |
| utah-state-parks | json | 175 | 175 | 65 | 65 | 0 | 0 | ok |
| cedar-city | ical x16 categories | 47 | 40 | 40 | 40 | 29 | 0 | ok |
| springdale | ical x8 categories | 83 | 59 | 59 | 59 | 7 | 0 | ok |
| kanab | ical x1 categories | 23 | 23 | 23 | 23 | 23 | 0 | ok |
| hurricane | ical x3 categories | 16 | 16 | 16 | 16 | 13 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 54 | 54 | 54 | 54 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 64 | 38 | 36 | 36 | 28 | 0 | ok |
| wc-library | ical x8 branches | 421 | 165 | 158 | 158 | 0 | 0 | ok |
| st-george | json | 380 | 18 | 18 | 18 | 0 | 0 | ok |
| santa-clara | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://www.santaclarautah.gov/events/?ical=1 (kept 74 earlier events) |
| virgin | ical x3 categories | 9 | 9 | 9 | 9 | 8 | 0 | ok |
| hv-chamber | json | 3 | 3 | 3 | 3 | 0 | 0 | ok |
| visit-cedar-city | json (simpleview) | 94 | 93 | 92 | 86 | 0 | 0 | ok |
| brian-head | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| mesquite | html (event pages) | 14 | 14 | 14 | 14 | 0 | 0 | ok |
| page-chamber | - | - | - | - | - | - | - | FAILED: HTTP 429 for https://pagechamber.com/events/?ical=1 (kept 8 earlier events) |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- St. George: 365 / 365
- Ivins: 326 / 326
- Cedar City: 143 / 114
- Hurricane: 127 / 114
- Santa Clara: 111 / 39
- Washington City: 94 / 66
- Springdale: 63 / 56
- Kanab: 23 / 0
- Hildale: 16 / 16
- Mesquite: 14 / 14
- Virgin: 9 / 1
- Page: 8 / 8
- Moab: 7 / 7
- Parowan: 7 / 7
- Green River: 6 / 6
- Brian Head: 4 / 4
- LaVerkin: 3 / 3
- Enoch: 1 / 1
- Sevier: 1 / 1
- Kanarraville: 1 / 1
- Toquerville: 1 / 1

## Categories

- theater-arts: 402
- civic: 180
- community: 164
- family-kids: 148
- music: 125
- learning: 62
- sports: 61
- holiday: 55
- festival: 50
- market: 48
- outdoors: 28
- food-drink: 7

## Links

- Checked 802 unique URLs: 802 ok, 0 broken
- Events whose url is a listing page, not a per-event page: 90

## Failures

- greater-zion: 403 Client Error: Forbidden for url: https://events.greaterzion.com/events/?ical=1
- santa-clara: 403 Client Error: Forbidden for url: https://www.santaclarautah.gov/events/?ical=1
- page-chamber: HTTP 429 for https://pagechamber.com/events/?ical=1

## Announcements (news items needing a human): 10
