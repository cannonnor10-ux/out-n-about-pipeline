# Out N About events pipeline report

Generated: 2026-11-29T13:47:50+00:00 (run took 1005.6s)

## Totals

- Normalized from feeds: 1295
- After area and date filters: 1274 (dropped: {'past': 20, 'outside_area': 0, 'no_location': 1})
- After dedupe: 1143 (168 duplicates merged)
- Visible by default: 989; civic meetings hidden: 154
- Review status: {'approved': 1, 'pending': 1142}; approved and public: 1
- Upcoming in next 14 days: 363 total, 342 visible, 21 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | json | 443 | 443 | 443 | 280 | 0 | 0 | ok |
| tuacahn | json | 286 | 286 | 286 | 286 | 0 | 0 | ok |
| utah-state-parks | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1 (kept 37 earlier events) |
| cedar-city | ical x16 categories | 48 | 38 | 38 | 38 | 28 | 0 | ok |
| springdale | ical x8 categories | 27 | 22 | 22 | 22 | 2 | 0 | ok |
| kanab | ical x1 categories | 21 | 21 | 21 | 21 | 21 | 0 | ok |
| hurricane | ical x3 categories | 9 | 9 | 9 | 9 | 7 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 105 | 105 | 105 | 105 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 64 | 38 | 26 | 26 | 20 | 0 | ok |
| wc-library | ical x8 branches | 334 | 141 | 136 | 136 | 0 | 0 | ok |
| st-george | json | 379 | 14 | 14 | 14 | 0 | 0 | ok |
| santa-clara | json | 77 | 77 | 77 | 77 | 72 | 0 | ok |
| virgin | ical x3 categories | 5 | 5 | 5 | 5 | 4 | 0 | ok |
| hv-chamber | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| visit-cedar-city | json (simpleview) | 77 | 77 | 76 | 71 | 0 | 0 | ok |
| brian-head | json | 0 | 0 | 0 | 0 | 0 | 0 | ok |
| mesquite | html (event pages) | 8 | 8 | 5 | 5 | 0 | 0 | ok |
| page-chamber | ical | 10 | 10 | 10 | 10 | 0 | 0 | ok |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- St. George: 313 / 313
- Ivins: 311 / 311
- Cedar City: 124 / 96
- Hurricane: 109 / 102
- Santa Clara: 107 / 35
- Washington City: 89 / 69
- Springdale: 24 / 22
- Kanab: 21 / 0
- Hildale: 11 / 11
- Page: 10 / 10
- Parowan: 6 / 6
- Mesquite: 5 / 5
- Virgin: 5 / 1
- LaVerkin: 3 / 3
- Enoch: 2 / 2
- Kanarraville: 1 / 1
- Brian Head: 1 / 1
- Paragonah: 1 / 1

## Categories

- theater-arts: 341
- family-kids: 156
- civic: 154
- community: 150
- music: 104
- holiday: 81
- sports: 46
- learning: 44
- market: 31
- festival: 26
- outdoors: 6
- food-drink: 4

## Links

- Checked 933 unique URLs: 933 ok, 0 broken
- Events whose url is a listing page, not a per-event page: 131

## Failures

- utah-state-parks: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1

## Announcements (news items needing a human): 10
