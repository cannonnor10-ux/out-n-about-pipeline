# Out N About events pipeline report

Generated: 2026-12-06T13:39:28+00:00 (run took 910.5s)

## Totals

- Normalized from feeds: 1244
- After area and date filters: 1234 (dropped: {'past': 9, 'outside_area': 0, 'no_location': 1})
- After dedupe: 1136 (140 duplicates merged)
- Visible by default: 976; civic meetings hidden: 160
- Review status: {'pending': 1136}; approved and public: 0
- Upcoming in next 14 days: 387 total, 370 visible, 17 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | json | 353 | 353 | 353 | 217 | 0 | 0 | ok |
| tuacahn | json | 279 | 279 | 279 | 279 | 0 | 0 | ok |
| utah-state-parks | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1 (kept 36 earlier events) |
| cedar-city | ical x16 categories | 43 | 36 | 36 | 36 | 28 | 0 | ok |
| springdale | ical x8 categories | 69 | 61 | 61 | 61 | 1 | 0 | ok |
| kanab | ical x1 categories | 20 | 20 | 20 | 20 | 20 | 0 | ok |
| hurricane | - | - | - | - | - | - | - | FAILED: HTTP 500 for https://www.cityofhurricane.com/RSSFeed.aspx?ModID=58&CID=All-calendar.xml (kept 6 earlier events) |
| utah-tech | rss x2 (public + full, filtered) | 121 | 121 | 121 | 121 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 60 | 37 | 35 | 35 | 29 | 0 | ok |
| wc-library | ical x8 branches | 306 | 132 | 128 | 128 | 0 | 0 | ok |
| st-george | json | 379 | 12 | 12 | 12 | 0 | 0 | ok |
| santa-clara | json | 76 | 76 | 76 | 76 | 72 | 0 | ok |
| virgin | ical x3 categories | 5 | 5 | 5 | 5 | 5 | 0 | ok |
| hv-chamber | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| visit-cedar-city | json (simpleview) | 83 | 83 | 82 | 78 | 0 | 0 | ok |
| brian-head | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| mesquite | html (event pages) | 7 | 7 | 4 | 4 | 0 | 0 | ok |
| page-chamber | ical | 20 | 20 | 20 | 20 | 0 | 0 | ok |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- Ivins: 300 / 300
- St. George: 283 / 283
- Cedar City: 129 / 101
- Santa Clara: 103 / 31
- Washington City: 98 / 69
- Hurricane: 91 / 86
- Springdale: 64 / 63
- Kanab: 20 / 0
- Page: 20 / 20
- Hildale: 8 / 8
- Parowan: 6 / 6
- Virgin: 5 / 0
- Mesquite: 4 / 4
- Brian Head: 2 / 2
- Kanarraville: 1 / 1
- Enoch: 1 / 1
- Paragonah: 1 / 1

## Categories

- theater-arts: 318
- community: 191
- civic: 160
- family-kids: 145
- music: 94
- holiday: 70
- sports: 51
- learning: 44
- market: 29
- festival: 22
- outdoors: 7
- food-drink: 5

## Links

- Checked 895 unique URLs: 891 ok, 4 broken
- Events whose url is a listing page, not a per-event page: 156
  - https://events.greaterzion.com/event/45th-state-of-mind-by-ben-steele-208/ (429)
  - https://events.greaterzion.com/event/christmas-on-the-farm-2026-20/ (429)
  - https://events.greaterzion.com/event/fractured-lands-fractured-narratives-27/ (429)
  - https://events.greaterzion.com/event/ryan-shupe-the-rubberband-christmas-hurricane/ (429)

## Failures

- utah-state-parks: 403 Client Error: Forbidden for url: https://stateparks.utah.gov/events/?ical=1
- hurricane: HTTP 500 for https://www.cityofhurricane.com/RSSFeed.aspx?ModID=58&CID=All-calendar.xml

## Announcements (news items needing a human): 10
