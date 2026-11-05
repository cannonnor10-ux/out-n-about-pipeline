# Out N About events pipeline report

Generated: 2026-11-05T08:47:55+00:00 (run took 1023.9s)

## Totals

- Normalized from feeds: 960
- After area and date filters: 840 (dropped: {'past': 9, 'outside_area': 107, 'no_location': 4})
- After dedupe: 840 (0 duplicates merged)
- Visible by default: 761; civic meetings hidden: 79
- Review status: {'approved': 1, 'pending': 839}; approved and public: 1
- Upcoming in next 14 days: 219 total, 201 visible, 18 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | - | - | - | - | - | - | - | FAILED: 403 Client Error: Forbidden for url: https://events.greaterzion.com/events/?ical=1 |
| tuacahn | json | 292 | 292 | 292 | 292 | 0 | 0 | ok |
| utah-state-parks | json | 175 | 175 | 65 | 65 | 0 | 0 | ok |
| cedar-city | - | - | - | - | - | - | - | FAILED: HTTPSConnectionPool(host='www.cedarcityut.gov', port=443): Max retries exceeded with url: /RSSFeed.aspx?ModID=58&CID=All-calendar.xml (Caused by ConnectTimeoutError(<HTTPSConnection(host='www.cedarcityut.gov', port=443) at 0x7fd7b8307890>, 'Connection to www.cedarcityut.gov timed out. (connect timeo |
| springdale | ical x8 categories | 83 | 59 | 59 | 59 | 7 | 0 | ok |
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
| visit-cedar-city | json (simpleview) | 94 | 93 | 92 | 92 | 0 | 0 | ok |
| brian-head | json | 1 | 1 | 1 | 1 | 0 | 0 | ok |
| mesquite | html (event pages) | 14 | 14 | 14 | 14 | 0 | 0 | ok |
| page-chamber | - | - | - | - | - | - | - | FAILED: HTTP 429 for https://pagechamber.com/events/?ical=1 |
| newsletters | newsletter inbox (deterministic) | 0 | 0 | 0 | 0 | 0 | 0 | ok |

## Per town (all / visible)

- Ivins: 309 / 309
- Cedar City: 109 / 109
- St. George: 90 / 90
- Washington City: 82 / 54
- Hurricane: 65 / 52
- Springdale: 59 / 52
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

- theater-arts: 197
- community: 152
- family-kids: 97
- music: 86
- civic: 79
- learning: 61
- sports: 52
- holiday: 44
- market: 27
- outdoors: 21
- festival: 17
- food-drink: 7

## Links

- Checked 769 unique URLs: 769 ok, 0 broken
- Events whose url is a listing page, not a per-event page: 90

## Failures

- greater-zion: 403 Client Error: Forbidden for url: https://events.greaterzion.com/events/?ical=1
- cedar-city: HTTPSConnectionPool(host='www.cedarcityut.gov', port=443): Max retries exceeded with url: /RSSFeed.aspx?ModID=58&CID=All-calendar.xml (Caused by ConnectTimeoutError(<HTTPSConnection(host='www.cedarcityut.gov', port=443) at 0x7fd7b8307890>, 'Connection to www.cedarcityut.gov timed out. (connect timeo
- santa-clara: 403 Client Error: Forbidden for url: https://www.santaclarautah.gov/events/?ical=1
- page-chamber: HTTP 429 for https://pagechamber.com/events/?ical=1

## Announcements (news items needing a human): 10
