# Sources tried (Nov 3, 2026)

Every site was checked for robots.txt and, where a terms page exists, for scraping clauses, then
tested with a polite bot User-Agent (`OutNAboutEventsBot/0.2 (+site URL)`) at 1 request per second
or the site's Crawl-delay. Preference order: iCal, RSS, JSON, JSON-LD, then a small HTML scraper.
The pipeline now enforces robots.txt and per-host delays in `util.get` and in the link checker.

| Source | What we found | Result |
|---|---|---|
| Washington City (washingtonutah.gov, was washingtoncity.org) | City calendar is Google Calendar rendered server-side, no public calendar id or feed. robots allows all; Content-Signal search=yes, ai-train=no | **Scraper built** (`washington_city`): month list, 3 months. Meetings and court tagged civic |
| Washington City rec center, Washington Fields, parks | Static pages; events appear on the city calendar, the library and Greater Zion | Covered by the sources above |
| Washington County Library (washco.libcal.com) | LibCal public iCal per branch (8 branches incl. Washington City). Crawl-delay 10 | **Feed added** (`wc-library`): "Free Library Program" only (room bookings, staff and closures dropped) |
| St. George city + St. George Recreation (sgcityutah.gov) | Revize calendar JSON the city page itself loads; 16 sub-calendars | **Feed added** (`st-george`): Events, Races, Community Arts, Art Museum, Thunder Junction, Nature Center. League games, fitness classes, bus notices and meetings skipped |
| Ivins (ivinsutah.gov) | Tockify calendar with iCal at tockify.com/api/feeds/ics/ivins | **Blocked by robots**: tockify.com robots.txt disallows /api/ for all agents. Ask Ivins for a feed or a direct listing |
| Santa Clara (santaclarautah.gov) | The Events Calendar REST API | **Feed added** (`santa-clara`), mostly meetings (hidden) plus city events |
| Hurricane Valley Chamber (hvchamber.com) | The Events Calendar REST API, Crawl-delay 10 | **Feed added** (`hv-chamber`), 3 items |
| Visit Hurricane Valley (visithurricanevalley.com) | Events Calendar API, 0 upcoming | Nothing available |
| Hurricane Valley Heritage Park / Pioneer Museum | No events calendar; Greater Zion venue page empty | Nothing available |
| Virgin (virgin.utah.gov) | CivicPlus iCal | **Feed added** (`virgin`), meetings only today (hidden) |
| La Verkin (laverkin.gov) | Cloudflare bot challenge (403) | **Blocked** (bot protection). Not bypassed |
| Toquerville (toquerville.utah.gov) | Cloudflare bot challenge (403) | **Blocked** (bot protection). Not bypassed |
| Enterprise (enterpriseutah.org) | 8 Google Calendars, all facility bookings ("Busy"); calendar.google.com robots disallows /calendar/ | Nothing available |
| Kanab city | Already a source (CivicPlus, meetings) | No change |
| Kane County tourism (visitsouthernutah.com) | Vue app, no feed or JSON found in page traffic | Nothing available |
| Visit Cedar City (visitcedarcity.com) | Simpleview events JSON (same calls the site makes), Crawl-delay 2. Includes SUU, SUMA, Parowan, Brian Head, Enoch | **Feed added** (`visit-cedar-city`) |
| Utah Shakespeare Festival (bard.org) | 2027 season calendar (June to Oct) as an HTML grid, no feed | Not built now (nothing in the 180 day window). Plan: one import per season |
| SUU events (events.suu.edu, Localist) | Localist API exists, but the server sends an incomplete TLS chain, so verified HTTPS fails | **Not working** (TLS). Fix: bundle the SSL.com intermediate cert. Most public SUU events already arrive via Visit Cedar City |
| Southern Utah Museum of Art (SUMA) | Listed in Visit Cedar City and SUU | Covered via Visit Cedar City |
| Utah Tech full calendar (calendar.utahtech.edu) | LiveWhale RSS of all events (150 items, about 3 weeks) | **Feed extended** (`utah-tech`): Arts And Culture, Athletics, Public Events kept; club meetings skipped |
| Tuacahn | Already a source | No change |
| Brian Head Resort (brianhead.com) | The Events Calendar REST API, Crawl-delay 10 | **Feed added** (`brian-head`), 1 item today |
| Zion Canyon visitor bureau (zionpark.com) | Wix site, no feed, no JSON-LD events | Nothing available |
| Springdale | Already a source | No change |
| Visit Utah (visitutah.com) | Curated statewide signature events, no dates feed | Not useful |
| Utah.com | JS-rendered listing, no feed | Not useful (Greater Zion covers the area) |
| NowPlayingUtah (Utah Cultural Alliance) | Feeds Greater Zion already; robots disallows /api/v1/syndication/ | **Not scraped**. Recommend asking UCA for syndication |
| Mesquite city (mesquitenv.gov) | Webflow event pages with AddEvent data (start, end, zone) | **Scraper built** (`mesquite`), Pacific time |
| Visit Mesquite (visitmesquite.com) | Simpleview, but the events API returns Akamai "Access Denied" | **Blocked** (bot protection). Not bypassed |
| Overton / Moapa Valley Events (moapavalleyevents.com) | Events Manager iCal: future feed lists only club meetings; full feed is a 2.4 MB file back to 2018 that is cut off | Not built (low value). Moapa Valley Chamber returns 403 |
| Page AZ city (cityofpage.org, events.cityofpage.org) | News RSS already a source; events site has no structured dates | No change |
| Page-Lake Powell Chamber (pagechamber.com) | The Events Calendar iCal export | **Feed added** (`page-chamber`) |
| Lake Powell / Glen Canyon NRA | NPS API (needs the free key, not created in this job) | Later, with the NPS key |
| St. George Chamber (stgeorgechamber.com) | Modern Events Calendar API returns an empty list; events page empty | Nothing available |
| Downtown Farmers Market St. George (downtownfarmerstg.com) | No calendar; Saturdays at Vernon Worthen Park, already listed by Greater Zion / NowPlayingUtah | Covered via Greater Zion. Could add as a venue-confirmed recurring item later |
| Red Cliffs Mall (redcliffsmall.com) | Terms: "You may not use spiders, robots, data mining..." | **Blocked by terms** |
| Dixie Center (dixiecenter.com) | Public Google Calendar (3 items); calendar.google.com robots disallows /calendar/ | **Blocked by robots**. Ask the Dixie Center to share events directly |
| Eventbrite public pages | Terms 13.1: no scraping, crawling or automated extraction | **Blocked by terms** |
| Meetup public iCal | Terms 5.4 forbid automated extraction for commercial purposes | **Blocked by terms** |
| Facebook | Off limits (Cannon's rule) | Not used |
