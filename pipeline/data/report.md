# Out N About events pipeline report

Generated: 2026-12-28T23:42:43+00:00 (run took 962.6s)

## Totals

- Normalized from feeds: 1061
- After area and date filters: 967 (dropped: {'past': 21, 'outside_area': 70, 'no_location': 3})
- After dedupe: 1195 (20 duplicates merged)
- Visible by default: 1009; civic meetings hidden: 186
- Review status: {'pending': 1195}; approved and public: 0
- Upcoming in next 14 days: 151 total, 140 visible, 11 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | json | 298 | 298 | 297 | 281 | 0 | 0 | ok |
| tuacahn | - | - | - | - | - | - | - | FAILED: robots.txt disallows https://www.tuacahn.org/events/?ical=1 (kept 248 earlier events) |
| utah-state-parks | json | 160 | 160 | 87 | 87 | 0 | 0 | ok |
| cedar-city | ical x16 categories | 36 | 32 | 32 | 32 | 27 | 0 | ok |
| springdale | ical x8 categories | 33 | 31 | 31 | 31 | 0 | 0 | ok |
| kanab | ical x1 categories | 18 | 18 | 18 | 18 | 18 | 0 | ok |
| hurricane | ical x5 categories | 46 | 46 | 46 | 46 | 46 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 107 | 107 | 107 | 107 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 60 | 37 | 24 | 24 | 20 | 0 | ok |
| wc-library | ical x8 branches | 316 | 128 | 127 | 127 | 1 | 0 | ok |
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

- Ivins: 416 / 416
- St. George: 238 / 238
- Hurricane: 139 / 92
- Santa Clara: 96 / 24
- Cedar City: 93 / 66
- Washington City: 80 / 60
- Brian Head: 58 / 58
- Springdale: 35 / 35
- Kanab: 18 / 0
- Page: 6 / 6
- Sterling: 4 / 4
- Moab: 4 / 4
- Virgin: 2 / 0
- Hildale: 1 / 1
- Green River: 1 / 1
- Enoch: 1 / 1
- Parowan: 1 / 1
- Mesquite: 1 / 1
- Paragonah: 1 / 1

## Categories

- theater-arts: 376
- civic: 186
- community: 157
- music: 105
- family-kids: 101
- learning: 83
- sports: 56
- holiday: 49
- outdoors: 35
- festival: 26
- market: 18
- food-drink: 3

## Links

- Checked 532 unique URLs: 510 ok, 22 broken
- Events whose url is a listing page, not a per-event page: 131
  - https://stateparks.utah.gov/event/adventure-the-arts-4/ (403)
  - https://stateparks.utah.gov/event/adventure-the-arts-5/ (403)
  - https://stateparks.utah.gov/event/adventure-the-arts/ (403)
  - https://stateparks.utah.gov/event/campfire-confections/ (403)
  - https://stateparks.utah.gov/event/community-action-trash-cleanup-11/ (403)
  - https://stateparks.utah.gov/event/community-action-trash-cleanup-12/ (403)
  - https://stateparks.utah.gov/event/community-action-trash-cleanup-13/ (403)
  - https://stateparks.utah.gov/event/community-action-trash-cleanup-14/ (403)
  - https://stateparks.utah.gov/event/community-action-trash-cleanup-15/ (403)
  - https://stateparks.utah.gov/event/community-action-trash-cleanup-16/ (403)
  - https://stateparks.utah.gov/event/community-action-weed-pulling-12/ (403)
  - https://stateparks.utah.gov/event/community-action-weed-pulling-13/ (403)
  - https://stateparks.utah.gov/event/community-action-weed-pulling-14/ (403)
  - https://stateparks.utah.gov/event/community-action-weed-pulling-15/ (403)
  - https://stateparks.utah.gov/event/community-action-weed-pulling-16/ (403)
  - https://stateparks.utah.gov/event/community-action-weed-pulling-9/ (403)
  - https://stateparks.utah.gov/event/eko-love-your-parks/ (403)
  - https://stateparks.utah.gov/event/eko-trail-challenge-2/ (403)
  - https://stateparks.utah.gov/event/eko-winter-adventure/ (403)
  - https://stateparks.utah.gov/event/eko-winter-games/ (403)
  - https://stateparks.utah.gov/event/first-day-hike-dead-horse-point-2/ (403)
  - https://stateparks.utah.gov/event/first-day-hike-dead-horse-point-3/ (403)

## Failures

- tuacahn: robots.txt disallows https://www.tuacahn.org/events/?ical=1

## Announcements (news items needing a human): 10
