# Out N About events pipeline (local prototype)

Pulls events from public feeds across lower Utah plus the Nevada and Arizona
edges, normalizes them to one schema, filters to the coverage area, drops past
events, hides civic meetings by default, merges duplicates across sources, keeps
a human review queue, checks every event link, and writes JSON plus a report.

It only normalizes what the feeds return. It never writes or guesses events.
Nothing here is deployed or scheduled, and it uses no accounts or API keys.

## Run it

    ./run.sh                          # full run (creates .venv on first run)
    ./run.sh --no-linkcheck           # skip link checks
    ./run.sh --only tuacahn,kanab     # some sources only
    ./run.sh --fresh-links            # ignore the 24 hour link cache

Python 3.11+ with requests, feedparser, icalendar, recurring-ical-events,
python-dateutil (see requirements.txt).

## Outputs (data/)

| File | What it is |
|---|---|
| events.json | Every upcoming in-area event after dedupe, all review statuses, civic included (flagged) |
| events_public.json | What the site would show: review_status approved and not hidden_by_default |
| review_state.json | Review decisions keyed by event id. Survives re-runs |
| announcements.json | News items from feeds with no event date (City of Page). Need a human |
| report.md, report.json | Counts per source, per town, per category, next 14 days, link check, failures |
| linkcheck.json | Last result per URL (status, final URL, time checked) |
| run.log | Append-only run log (Mountain time) |

## Review queue

New ids start as pending. Ids are stable (source plus the feed's own event id),
so a decision sticks across runs.

    .venv/bin/python -m ona_pipeline.review stats
    .venv/bin/python -m ona_pipeline.review list --status pending --source greater-zion --limit 30
    .venv/bin/python -m ona_pipeline.review list --civic            # include meetings
    .venv/bin/python -m ona_pipeline.review approve <id> [<id> ...]
    .venv/bin/python -m ona_pipeline.review reject <id> --note "duplicate of tuacahn listing"
    .venv/bin/python -m ona_pipeline.review approve-source tuacahn  # bulk, trusted source, skips civic
    .venv/bin/python -m ona_pipeline.review reset <id>

Every approve or reject also rewrites events.json and events_public.json.

## Event schema

| Field | Notes |
|---|---|
| id | `<source>-<12 hex>`, stable across runs |
| title | Feed title, HTML stripped. Springdale time prefixes like "4PM-6PM" are removed because the time is in start/end |
| description | Plain text, up to about 700 characters |
| start, end | ISO 8601 with offset in the event's display time zone, or `YYYY-MM-DD` when all_day. end can be null |
| all_day | true or false |
| timezone | America/Denver for Utah. America/Phoenix for Arizona towns (no DST). America/Los_Angeles for Nevada towns (Mesquite, Overton and others are on Pacific time) |
| venue, address | As given by the feed |
| town, state | Matched from venue, address, landmarks (Zion, Snow Canyon, Tuacahn...) or ZIP. town_source says feed, source default or regional source |
| lat, lon | Only when the feed gives them, else null |
| category | music, theater-arts, festival, market, outdoors, sports, family-kids, food-drink, learning, holiday, community, civic |
| source_categories | The feed's own categories |
| free, free_basis | true or false only from a feed cost field or explicit "free" wording, else null |
| cost | Feed cost text if any |
| url | The real event page on the source site. Google and other redirect wrappers are rejected. url_kind is event_page or listing |
| external_url | The organizer's own link from the feed (tickets etc.), if any |
| source, source_event_id, fetched_at | Provenance. fetched_at is UTC |
| is_civic, civic_reason, hidden_by_default | Council and commission meetings, boards, holidays and office closures |
| review_status | pending, approved, rejected |
| also_listed_on | Duplicates merged into this record: source, url, id, title |
| url_ok, url_status | Result of the link check |

## Sources (all re-verified Nov 3, 2026; 10 added the same day)

| Name | Endpoint | Notes |
|---|---|---|
| greater-zion | https://events.greaterzion.com/wp-json/tribe/events/v1/events (iCal fallback /events/?ical=1) | Regional aggregator, lowest dedupe priority |
| tuacahn | https://www.tuacahn.org/wp-json/tribe/events/v1/events | Venue default town Ivins |
| utah-state-parks | https://stateparks.utah.gov/wp-json/tribe/events/v1/events | Statewide. Only southern parks are kept (about 52 of 179 today: Frontier Homestead, Snow Canyon, Sand Hollow) |
| cedar-city | https://www.cedarcityut.gov/iCalendar.aspx (16 category iCal feeds) | RSS fallback RSSFeed.aspx?ModID=58&CID=All-calendar.xml (10 items only) |
| springdale | https://www.springdale.utah.gov/iCalendar.aspx (8 category feeds) | Must use https://www. The http host returns 500 |
| kanab | https://www.kanab.utah.gov/iCalendar.aspx | Today it is all meetings, so all hidden as civic |
| hurricane | https://www.cityofhurricane.com/iCalendar.aspx | Mostly meetings, tagged civic |
| utah-tech | https://calendar.utahtech.edu/rss/public_events/ plus /live/rss/events/ (filtered to Arts And Culture, Athletics, Public Events) | No per-event links or end times. url points at the public events listing (url_kind listing) |
| city-of-page | https://cityofpage.org/feed/ | A news feed, not a calendar. No event dates, so items go to announcements.json and produce no events |
| washington-city | https://washingtonutah.gov/tex/page.php?category=info&section=calendar (HTML month list) | Scraper. Town Washington City. Meetings hidden |
| wc-library | https://washco.libcal.com/ical_subscribe.php?src=p&cid=<branch> (8 branches) | LibCal iCal, Free Library Program only, Crawl-delay 10 |
| st-george | https://sgcityutah.gov/_assets_/plugins/revizeCalendar/calendar_data_handler.php | Revize JSON, public calendars only, repeats expanded (max 12 per series) |
| santa-clara | https://www.santaclarautah.gov/wp-json/tribe/events/v1/events | Mostly meetings (hidden) |
| virgin | https://virgin.utah.gov/iCalendar.aspx | CivicPlus, meetings |
| hv-chamber | https://hvchamber.com/wp-json/tribe/events/v1/events | Crawl-delay 10 |
| visit-cedar-city | https://visitcedarcity.com/includes/rest_v2/plugins_events_events_by_date/find/ | Simpleview JSON (token from /plugins/core/get_simple_token/). Day-boundary dates only |
| brian-head | https://www.brianhead.com/wp-json/tribe/events/v1/events | Crawl-delay 10 |
| mesquite | https://www.mesquitenv.gov/events (+ each event page) | Scraper, Pacific time |
| page-chamber | https://pagechamber.com/events/?ical=1 | Events Calendar iCal, Arizona time |

Sources tried and not used (robots, terms, bot walls, or nothing there) are in SOURCES-TRIED.md.
Every request honors robots.txt and a per-host delay (1 s, or the site's Crawl-delay).

Dedupe priority (who wins a merge): venue's own site first (Tuacahn, Utah Tech,
State Parks), then city calendars, then Greater Zion.

## How dedupe works

Events are grouped by local start date. Within a date, two records from different
sources merge when the normalized titles match (lowercase, punctuation, years and
filler words removed) or are at least 85 percent similar, or one contains the other
(12+ characters), and the venues are similar (60 percent), contain each other, or
share a town. The higher priority record is kept and the other goes into
also_listed_on.

## Add a source

1. Find a machine-readable feed. Try in this order: `/wp-json/tribe/events/v1/events`
   (WordPress The Events Calendar), `/events/?ical=1`, CivicPlus `/iCalendar.aspx`,
   LiveWhale `/live/rss/events`, any `.ics` or RSS link on the calendar page.
2. If it matches an existing adapter (tribe, civicplus, ical_common), add a dict
   to `ona_pipeline/sources.py`:

       {"name": "st-george-city", "label": "City of St. George", "adapter": civicplus,
        "base": "https://www.example.gov", "default_town": "St. George", "civic_source": True},

   default_town is used only when the feed gives no location. Leave it None for
   regional or statewide feeds so out-of-area items get dropped.
3. Otherwise write `ona_pipeline/adapters/<name>.py` with `fetch(cfg, ctx)` that
   returns `{"events": [...], "problems": [...], "raw_count": n, "method": "...",
   "endpoint": url}` and builds each event with `schema.build(...)`.
4. Add a priority in `PRIORITY` and run `./run.sh --only <name> --no-linkcheck`.
5. New towns or landmarks go in `ona_pipeline/geo.py`.

## Known gaps

- No machine-readable feed found for: Mesquite NV, Visit Cedar City (visitcedarcity.com),
  Utah Shakespeare Festival, and the City of St. George site. These need a scraper
  (with each site's terms checked first) or a submit-an-event form.
- Arizona and Nevada edges are thin: City of Page is news only, and nothing yet for
  Mesquite, Overton, Fredonia or Kanab-area tourism. Time zone handling for AZ and NV
  is built and tested but no live AZ or NV events came through today.
- Utah Tech's RSS gives only the next 10 public events, no per-event links, no end times.
- NPS events (Zion, Bryce, Cedar Breaks, Pipe Spring, Glen Canyon) need the NPS API,
  which requires a free registered key. Skipped for now.
- Eventbrite and Ticketmaster need registered API keys. Skipped.
- Feeds rarely give cost, so free is mostly null. Coordinates come only from Tribe venues.
- Greater Zion is about 44 percent of events and most of the next 14 days. Its
  multi-day art exhibits appear once per day.
- Category tagging is keyword based and should be checked in review.
- Recurring iCal events are expanded 180 days ahead; Tribe JSON goes 365 days ahead.
- Link checks use HEAD then GET. Sites that block bots can show as broken even when
  the page works in a browser. Results that were OK within 24 hours are reused.

## Schedule

See SCHEDULE.md. GitHub Actions runs the weekly events refresh and Vercel deploy
(`.github/workflows/weekly-events.yml`) and pings Supabase every few days so the
free-tier project does not auto-pause (`.github/workflows/supabase-keepalive.yml`).

## Newsletters (added Nov 4, 2026)
| newsletters | newsletters/inbox/*.eml or *.json (exported from pivottrue@mail.grokbot.com) | `newsletter_inbox` adapter: ics attachments, JSON-LD, then date patterns. Always pending, no bulk approve. Source list and production mail options: NEWSLETTER-SOURCES.md. Tests: `.venv/bin/python -m tests.test_newsletter_inbox` (hand-written TEST fixtures) |

## Coverage area (widened Nov 4, 2026)
`geo.py` now covers the southern half of Utah (everything south of Payson: south Utah County, Juab,
Sanpete, Sevier, Millard, Piute, Wayne, Carbon, Emery, Grand, San Juan, plus the existing counties),
northern Arizona (Page, Fredonia, Marble Canyon, Flagstaff, Tusayan) and Nevada to Mesquite and Moapa
Valley. Town names that are common words or exist in other states (Price, Delta, Helper, Manti,
Moroni, Payson...) only count with a state hint ("Price, UT") or a ZIP; landmarks such as Arches,
Capitol Reef, Goblin Valley and Snow College map straight to a town.
