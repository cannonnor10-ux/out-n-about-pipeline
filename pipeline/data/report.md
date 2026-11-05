# Out N About events pipeline report

Generated: 2026-11-05T08:20:50+00:00 (run took 1092.3s)

## Totals

- Normalized from feeds: 913
- After area and date filters: 793 (dropped: {'past': 9, 'outside_area': 107, 'no_location': 4})
- After dedupe: 788 (5 duplicates merged)
- Visible by default: 713; civic meetings hidden: 75
- Review status: {'approved': 1, 'pending': 787}; approved and public: 1
- Upcoming in next 14 days: 194 total, 177 visible, 17 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://events.greaterzion.com/events/?ical=1 |
| tuacahn | json | 292 | 292 | 292 | 292 | 0 | 0 | ok |
| utah-state-parks | json | 175 | 175 | 65 | 65 | 0 | 0 | ok |
| cedar-city | rss-fallback | 12 | 12 | 12 | 12 | 3 | 1 | ok |
| springdale | - | - | - | - | - | - | - | FAILED: HTTPSConnectionPool(host='www.springdale.utah.gov', port=443): Read timed out. (read timeout=30) |
| kanab | ical x1 categories | 23 | 23 | 23 | 23 | 23 | 0 | ok |
| hurricane | ical x3 categories | 16 | 16 | 16 | 16 | 13 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 54 | 54 | 54 | 54 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 64 | 38 | 36 | 36 | 28 | 0 | ok |
| wc-library | ical x8 branches | 421 | 165 | 158 | 158 | 0 | 0 | ok |
| st-george | json | 380 | 18 | 18 | 18 | 0 | 0 | ok |
| santa-clara | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://www.santaclarautah.gov/events/?ical=1 |
| virgin | ical x3 categories | 9 | 9 | 9 | 9 | 8 | 0 | ok |
| hv-chamber | json | 3 | 3 | 3 | 3 | 0 | 0 | ok |
| visit-cedar-city | json (simpleview) | 94 | 93 | 92 | 87 | 0 | 0 | ok |
| brian-head | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| mesquite | html (event pages) | 14 | 14 | 14 | 14 | 0 | 0 | ok |
| page-chamber | - | - | - | - | - | - | - | FAILED: HTTP 429 for https://pagechamber.com/events/?ical=1 |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- Ivins: 309 / 309
- Cedar City: 116 / 113
- St. George: 90 / 90
- Washington City: 82 / 54
- Hurricane: 65 / 52
- Santa Clara: 37 / 37
- Kanab: 23 / 0
- Hildale: 16 / 16
- Mesquite: 14 / 14
- Virgin: 9 / 1
- Moab: 7 / 7
- Parowan: 7 / 7
- Green River: 6 / 6
- Brian Head: 4 / 4
- Enoch: 1 / 1
- Sevier: 1 / 1
- Kanarraville: 1 / 1

## Categories

- theater-arts: 189
- community: 145
- family-kids: 97
- music: 85
- civic: 75
- learning: 61
- holiday: 44
- market: 27
- sports: 24
- outdoors: 20
- festival: 15
- food-drink: 6

## Links

- Checked 716 unique URLs: 716 ok, 0 broken
- Events whose url is a listing page, not a per-event page: 90

## Failures

- greater-zion: 403 Client Error: Forbidden for url: https://events.greaterzion.com/events/?ical=1
- cedar-city: category discovery failed: HTTPSConnectionPool(host='www.cedarcityut.gov', port=443): Read timed out. (read timeout=30); using RSS
- springdale: HTTPSConnectionPool(host='www.springdale.utah.gov', port=443): Read timed out. (read timeout=30)
- santa-clara: 403 Client Error: Forbidden for url: https://www.santaclarautah.gov/events/?ical=1
- page-chamber: HTTP 429 for https://pagechamber.com/events/?ical=1

## Announcements (news items needing a human): 10
