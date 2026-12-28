# Out N About events pipeline report

Generated: 2026-12-28T21:23:35+00:00 (run took 937.2s)

## Totals

- Normalized from feeds: 999
- After area and date filters: 979 (dropped: {'past': 19, 'outside_area': 0, 'no_location': 1})
- After dedupe: 905 (106 duplicates merged)
- Visible by default: 719; civic meetings hidden: 186
- Review status: {'pending': 905}; approved and public: 0
- Upcoming in next 14 days: 111 total, 100 visible, 11 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | json | 150 | 150 | 150 | 48 | 0 | 0 | ok |
| tuacahn | json | 248 | 248 | 248 | 248 | 0 | 0 | ok |
| utah-state-parks | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1 (kept 32 earlier events) |
| cedar-city | ical x16 categories | 36 | 32 | 32 | 32 | 27 | 0 | ok |
| springdale | ical x8 categories | 33 | 31 | 31 | 31 | 0 | 0 | ok |
| kanab | ical x1 categories | 18 | 18 | 18 | 18 | 18 | 0 | ok |
| hurricane | ical x5 categories | 46 | 46 | 46 | 46 | 46 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 107 | 107 | 107 | 107 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 60 | 37 | 24 | 24 | 20 | 0 | ok |
| wc-library | ical x8 branches | 266 | 126 | 125 | 125 | 1 | 0 | ok |
| st-george | json | 379 | 10 | 10 | 10 | 0 | 0 | ok |
| santa-clara | json | 74 | 74 | 74 | 74 | 72 | 0 | ok |
| virgin | ical x3 categories | 2 | 2 | 2 | 2 | 2 | 0 | ok |
| hv-chamber | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| visit-cedar-city | json (simpleview) | 48 | 48 | 47 | 43 | 0 | 0 | ok |
| brian-head | json | 57 | 57 | 57 | 57 | 0 | 0 | ok |
| mesquite | html (event pages) | 6 | 6 | 1 | 1 | 0 | 0 | ok |
| page-chamber | ical | 6 | 6 | 6 | 6 | 0 | 0 | ok |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- Ivins: 259 / 259
- St. George: 168 / 168
- Santa Clara: 95 / 23
- Cedar City: 93 / 66
- Hurricane: 92 / 45
- Washington City: 76 / 56
- Brian Head: 58 / 58
- Springdale: 33 / 33
- Kanab: 18 / 0
- Page: 6 / 6
- Virgin: 2 / 0
- Hildale: 1 / 1
- Enoch: 1 / 1
- Parowan: 1 / 1
- Mesquite: 1 / 1
- Paragonah: 1 / 1

## Categories

- theater-arts: 199
- civic: 186
- community: 155
- family-kids: 97
- music: 72
- learning: 56
- sports: 48
- holiday: 44
- festival: 19
- market: 18
- outdoors: 8
- food-drink: 3

## Links

- Checked 655 unique URLs: 655 ok, 0 broken
- Events whose url is a listing page, not a per-event page: 131

## Failures

- utah-state-parks: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1

## Announcements (news items needing a human): 10
