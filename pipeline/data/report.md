# Out N About events pipeline report

Generated: 2026-11-22T13:38:42+00:00 (run took 938.0s)

## Totals

- Normalized from feeds: 1311
- After area and date filters: 1295 (dropped: {'past': 15, 'outside_area': 0, 'no_location': 1})
- After dedupe: 1167 (173 duplicates merged)
- Visible by default: 1056; civic meetings hidden: 111
- Review status: {'approved': 1, 'pending': 1166}; approved and public: 1
- Upcoming in next 14 days: 301 total, 287 visible, 14 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | json | 498 | 498 | 498 | 325 | 0 | 0 | ok |
| tuacahn | json | 289 | 289 | 289 | 289 | 0 | 0 | ok |
| utah-state-parks | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1 (kept 45 earlier events) |
| cedar-city | ical x16 categories | 51 | 0 | 0 | 0 | 0 | 51 | ok |
| springdale | ical x8 categories | 45 | 36 | 36 | 36 | 3 | 0 | ok |
| kanab | ical x1 categories | 22 | 0 | 0 | 0 | 0 | 22 | ok |
| hurricane | ical x3 categories | 11 | 11 | 11 | 11 | 9 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 108 | 108 | 107 | 107 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 64 | 38 | 29 | 29 | 23 | 0 | ok |
| wc-library | ical x8 branches | 341 | 136 | 134 | 134 | 0 | 0 | ok |
| st-george | json | 379 | 14 | 14 | 14 | 0 | 0 | ok |
| santa-clara | json | 75 | 75 | 75 | 75 | 72 | 0 | ok |
| virgin | ical x3 categories | 5 | 5 | 5 | 5 | 4 | 0 | ok |
| hv-chamber | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| visit-cedar-city | json (simpleview) | 84 | 84 | 83 | 83 | 0 | 0 | ok |
| brian-head | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| mesquite | html (event pages) | 9 | 9 | 6 | 6 | 0 | 0 | ok |
| page-chamber | ical | 6 | 6 | 6 | 6 | 0 | 0 | ok |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- St. George: 347 / 347
- Ivins: 317 / 317
- Hurricane: 118 / 109
- Santa Clara: 105 / 33
- Cedar City: 96 / 96
- Washington City: 92 / 69
- Springdale: 38 / 35
- Hildale: 14 / 14
- Parowan: 9 / 9
- Mesquite: 6 / 6
- Page: 6 / 6
- Virgin: 5 / 1
- Brian Head: 3 / 3
- LaVerkin: 3 / 3
- Enoch: 2 / 2
- Green River: 2 / 2
- Moab: 2 / 2
- Toquerville: 1 / 1
- Kanarraville: 1 / 1

## Categories

- theater-arts: 371
- family-kids: 163
- community: 152
- civic: 111
- music: 107
- holiday: 80
- sports: 61
- learning: 43
- market: 33
- festival: 29
- outdoors: 12
- food-drink: 5

## Links

- Checked 976 unique URLs: 970 ok, 6 broken
- Events whose url is a listing page, not a per-event page: 136
  - https://events.greaterzion.com/event/2026-the-nutcracker-by-westside-studios/ (429)
  - https://events.greaterzion.com/event/artist-favorites-show-26/ (429)
  - https://events.greaterzion.com/event/christmas-on-the-farm-2026/ (429)
  - https://events.greaterzion.com/event/fear-alchemy-by-aziza-abdieva-1297/ (429)
  - https://events.greaterzion.com/event/movie-meetup-17/ (429)
  - https://events.greaterzion.com/event/st-george-opera-presents-valentines-concert/ (429)

## Failures

- utah-state-parks: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1

## Announcements (news items needing a human): 10
