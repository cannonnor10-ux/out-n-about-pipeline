# Out N About events pipeline report

Generated: 2026-12-29T17:30:55+00:00 (run took 965.5s)

## Totals

- Normalized from feeds: 1057
- After area and date filters: 964 (dropped: {'past': 19, 'outside_area': 71, 'no_location': 3})
- After dedupe: 1192 (20 duplicates merged)
- Visible by default: 1006; civic meetings hidden: 186
- Review status: {'pending': 1192}; approved and public: 0
- Upcoming in next 14 days: 148 total, 137 visible, 11 civic

## Per source

| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |
|---|---|---|---|---|---|---|---|---|
| greater-zion | json | 292 | 292 | 292 | 276 | 0 | 0 | ok |
| tuacahn | - | - | - | - | - | - | - | FAILED: robots.txt disallows https://www.tuacahn.org/events/?ical=1 (kept 248 earlier events) |
| utah-state-parks | json | 159 | 159 | 86 | 86 | 0 | 0 | ok |
| cedar-city | ical x16 categories | 36 | 32 | 32 | 32 | 27 | 0 | ok |
| springdale | ical x8 categories | 31 | 29 | 29 | 29 | 0 | 0 | ok |
| kanab | ical x1 categories | 18 | 18 | 18 | 18 | 18 | 0 | ok |
| hurricane | ical x5 categories | 46 | 46 | 46 | 46 | 46 | 0 | ok |
| utah-tech | rss x2 (public + full, filtered) | 107 | 107 | 107 | 107 | 0 | 0 | ok |
| city-of-page | rss (news) | 10 | 0 | 0 | 0 | 0 | 0 | ok |
| washington-city | html (month list) | 60 | 37 | 24 | 24 | 20 | 0 | ok |
| wc-library | ical x8 branches | 320 | 130 | 129 | 129 | 1 | 0 | ok |
| st-george | json | 382 | 13 | 13 | 13 | 0 | 0 | ok |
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
- Hurricane: 138 / 91
- Santa Clara: 96 / 24
- Cedar City: 93 / 66
- Washington City: 81 / 61
- Brian Head: 58 / 58
- Springdale: 33 / 33
- Kanab: 18 / 0
- Page: 6 / 6
- Moab: 4 / 4
- Sterling: 3 / 3
- Virgin: 2 / 0
- Hildale: 1 / 1
- Green River: 1 / 1
- Enoch: 1 / 1
- Parowan: 1 / 1
- Mesquite: 1 / 1
- Paragonah: 1 / 1

## Categories

- theater-arts: 374
- civic: 186
- community: 159
- music: 105
- family-kids: 100
- learning: 83
- sports: 54
- holiday: 48
- outdoors: 36
- festival: 26
- market: 18
- food-drink: 3

## Links

- Checked 657 unique URLs: 635 ok, 22 broken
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
