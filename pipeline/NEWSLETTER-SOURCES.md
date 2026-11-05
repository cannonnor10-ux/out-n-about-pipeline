# Newsletter sources (researched Nov 4, 2026, nothing signed up yet)

Cannon approved collecting events from email newsletters sent to the project inbox
**pivottrue@mail.grokbot.com** (not his personal or work address). Nothing below has been
signed up for and no one has been contacted. Coverage is the southern half of Utah (everything
south of Payson), northern Arizona (Page, Fredonia, Marble Canyon, Flagstaff edge) and Nevada
out to Mesquite and Moapa Valley.

How each URL was checked (Nov 4, 2026, polite bot User-Agent, 1 request per second): the page
loads (HTTP 200) and has an email field in a plain form, with no password or payment field in the
form. **Form type** says what the signup needs:

- **simple**: email form, no captcha seen. Still a browser form fill (we do not post forms with scripts).
- **captcha**: email form protected by reCAPTCHA or hCaptcha. Browser form fill, may need a person for the captcha.
- **bot-walled**: the page returns 403/429 to scripts (Cloudflare, Constant Contact landing pages). It is a public signup page; open it in a browser to confirm the form and fill it.
- **notify-me**: CivicPlus "Notify Me" (email plus a checkbox per list). Choose the Calendar / Events / News lists only.
- **ask**: no public form; the site says to email a person. Needs Cannon's OK before anyone is contacted.

Priority: **High** = fills a known gap town (Washington City, Ivins, La Verkin, Toquerville, Virgin,
Kanab, Enterprise, Overton, Mesquite, Page, Dixie Center, Washington Fields) or a whole county
with no feed today. **Medium** = adds events in an area we partly cover. **Low** = mostly duplicates
or few events.

Patch AM (patch.com) is a free daily email per town with a "today's calendar" section built from
community submissions. It is the only email option found for several small towns. Its listings
are noisy (classes, church activities, ads), so every item stays pending for review like everything else.

## 1. Washington County, UT (St. George area)

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 1 | Washington City email news | City news and events, Washington Fields, community center | https://washingtonutah.gov/info/news (city says "Sign up at washingtoncity.org/news", which redirects here) | bot-walled (no email field visible to scripts; confirm in browser) | High |
| 2 | Patch AM Washington | Washington City community calendar | https://patch.com/utah/washington-ut/join | simple | High |
| 3 | Ivins City newsletter (Mailchimp) | Ivins city events, monthly PDF newsletter | https://mailchi.mp/dd6dedce21cf/ivins-city-newsletter-sign-up-form | simple (Mailchimp, form renders with JS) | High |
| 4 | Patch AM Ivins | Ivins, Kayenta, Tuacahn area | https://patch.com/utah/ivins-ut/join | simple | High |
| 5 | La Verkin City newsletter | La Verkin city events | https://www.laverkin.gov/home-page/page/la-verkin-city-newsletter | bot-walled (Cloudflare 403) | High |
| 6 | Patch AM La Verkin | La Verkin calendar | https://patch.com/utah/la-verkin-ut/join | simple | High |
| 7 | Toquerville City text and email | Toquerville city updates and events | https://www.toquerville.utah.gov/home-page/page/toquerville-city-can-now-text-and-email | bot-walled (Cloudflare 403) | High |
| 8 | Patch AM Toquerville | Toquerville calendar | https://patch.com/utah/toquerville-ut/join | simple | High |
| 9 | Patch AM Enterprise | Enterprise calendar | https://patch.com/utah/enterprise-ut/join | simple | High |
| 10 | Enterprise City newsletter | Enterprise city news and events | https://enterpriseutah.org/info/newsletter/ | simple | High |
| 11 | Hurricane City Notify Me | City news and events lists (Hurricane, near Virgin and La Verkin) | https://cityofhurricane.com/list.aspx?Mode=Subscribe | notify-me | Medium |
| 12 | Patch AM Hurricane | Hurricane Valley calendar | https://patch.com/utah/hurricane-ut/join | simple | Medium |
| 13 | Inside St. George (city newsletter) | City events, parks and rec, arts | https://lp.constantcontactpages.com/sl/UwZnlLq (linked from https://sgcityutah.gov/newsletter) | bot-walled (Constant Contact) | Medium |
| 14 | Patch AM St. George | St. George calendar | https://patch.com/utah/st-george-ut/join | simple | Medium |
| 15 | Santa Clara City newsletter | City events (Santa Clara calendar is mostly meetings) | https://lp.constantcontactpages.com/sl/obK4YXr/santaclarautahnewsletter | bot-walled (Constant Contact) | Medium |
| 16 | Patch AM Santa Clara | Santa Clara calendar | https://patch.com/utah/santa-clara-ut/join | simple | Medium |
| 17 | St. George Area Chamber | Chamber and community events | https://lp.constantcontactpages.com/sl/lpISjuX (linked from https://stgeorgechamber.com/news/newsletters/) | bot-walled (Constant Contact) | Medium |
| 18 | Tuacahn Center for the Arts | Shows, concerts, markets | https://www.tuacahn.org/ (signup form on the home page) | captcha | Low (already a feed) |
| 19 | Springdale Notify Me | Springdale town news and calendar | https://www.springdale.utah.gov/list.aspx?Mode=Subscribe | notify-me | Low (already a feed) |
| 20 | Patch AM Springdale | Springdale / Zion calendar | https://patch.com/utah/springdale-ut/join | simple | Low |
| 21 | Zion Forever Project | Zion talks, art invitational, park programs | https://www.zionpark.org/pages/newsletter-articles ("Join Our Newsletter" form) | captcha (Mailchimp) | Medium |
| 22 | Utah Cultural Alliance / NowPlayingUtah | Statewide arts events (feeds Greater Zion) | https://utahculturalalliance.app.neoncrm.com/subscribe.jsp?subscription=2 | captcha; the page also shows an optional login box: do not create an account | Low |
| 23 | St George News newsletters | Local news with event roundups | https://www.stgeorgeutah.com/newsletters/ | bot-walled (429) | Low |

Gaps with no email option found: **Virgin** (town site has no newsletter; use Patch Hurricane/La Verkin
and the CivicPlus feed already in the pipeline), **Dixie Center** (no public signup; recommend asking
the Dixie Center to share their calendar, needs Cannon's OK), **Washington Fields** (no separate
newsletter; covered by the Washington City news and Patch Washington), **Kayenta Arts** (members-only
e-newsletter or "email us to be added": **ask**), Washington County Library (monthly newsletter is
posted on its blog, no email form; already covered by the LibCal feed).

## 2. Iron and Beaver counties (Cedar City, Parowan, Brian Head, Beaver)

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 24 | Visit Cedar City e-newsletter | Cedar City, Brian Head, Parowan events | https://visitcedarcity.com/enewsletter/ | captcha | Low (already a feed) |
| 25 | Cedar City Notify Me | City news, events, calendar lists | https://www.cedarcityut.gov/list.aspx?Mode=Subscribe | notify-me | Medium |
| 26 | Cedar City News (city email) | City news with events | https://bit.ly/subscribe2cedar (goes to https://lp.constantcontactpages.com/su/ZF7z6bH/CedarCityNews) | bot-walled (Constant Contact) | Medium |
| 27 | Utah Shakespeare Festival | Season, Neil Simon festival, special events | https://lp.constantcontactpages.com/sl/4BgvT0W/usfsubscribe (linked from https://www.bard.org/) | bot-walled (Constant Contact) | Medium |
| 28 | Patch AM Cedar City | Cedar City calendar | https://patch.com/utah/cedar-city-ut/join | simple | Medium |
| 29 | Patch AM Parowan | Parowan, Brian Head calendar | https://patch.com/utah/parowan-ut/join | simple | Medium |
| 30 | Patch AM Beaver | Beaver, Milford, Minersville calendar | https://patch.com/utah/beaver-ut/join | simple | High (no feed today) |

## 3. Kane and Garfield counties, Arizona Strip (Kanab, Bryce, Escalante, Fredonia)

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 31 | Patch AM Kanab | Kanab calendar | https://patch.com/utah/kanab-ut/join | simple | High |
| 32 | Kane County Notify Me | County news and calendar lists (Kanab Center, tourism) | https://www.kane.utah.gov/list.aspx?Mode=Subscribe | notify-me | High |
| 33 | Patch AM Fredonia | Fredonia, AZ and the Strip | https://patch.com/arizona/fredonia-az/join | simple | Medium |
| 34 | Bryce Canyon Country (Garfield County tourism) | Panguitch, Tropic, Escalante, Boulder events | https://www.brycecanyoncountry.com/ (newsletter form on the home page) | captcha (Constant Contact) | High |
| 35 | Patch AM Panguitch | Panguitch calendar | https://patch.com/utah/panguitch-ut/join | simple | High |
| 36 | Patch AM Escalante | Escalante, Boulder calendar | https://patch.com/utah/escalante-ut/join | simple | Medium |
| 37 | Bryce Canyon Lodge email | Park lodge events and programs | https://www.visitbrycecanyon.com/email-sign-up | simple (form renders with JS; confirm in browser) | Low |
| 38 | The Insider (Garfield County weekly) | Garfield and Wayne community news and events | https://www.insiderutah.com/about-us/ | check first: the weekly email may require the $35/yr digital subscription; skip if paid | Low |

## 4. Page, Lake Powell, Marble Canyon, Flagstaff edge (Arizona)

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 39 | City of Page communications | City news and events | https://app.govoutreach.com/pagecityaz/public/communications/subscribe | simple (JS app; confirm in browser) | High |
| 40 | Page-Lake Powell Chamber | Chamber and community events | https://pagechamber.com/ (newsletter form on the home page) | simple | Medium (already a feed) |
| 41 | Visit Page Lake Powell | Page, Lake Powell, Marble Canyon events | https://www.visitpageaz.com/ (Mailchimp form) | simple | High |
| 42 | Patch AM Page | Page calendar | https://patch.com/arizona/page-az/join | simple | High |
| 43 | Ambassador Guides e-club | Lake Powell fishing and local deals | https://www.ambassadorguides.com/ambassador-guides-e-club/ | captcha | Low |
| 44 | Flagstaff 365 Happenings (Discover Flagstaff) | Weekly Flagstaff events email | https://www.flagstaffarizona.org/flagstaff-365-happenings/ | captcha (Constant Contact) | Medium (edge) |
| 45 | Patch AM Flagstaff | Flagstaff calendar | https://patch.com/arizona/flagstaff-az/join | simple | Low (edge) |
| 46 | Orpheum Theater Flagstaff | Concerts | https://orpheumflagstaff.com/booking/ (mailing list box) | bot-walled (403) | Low (edge) |

## 5. Nevada edge (Mesquite, Bunkerville, Overton, Moapa Valley)

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 47 | Mesquite Chamber newsletter and events | Mesquite business and community events | https://www.mesquitenvchamber.com/subscribe-to-our-newsletter-and-events | captcha | High |
| 48 | Virgin Valley Voice | Monthly community newsletter with a full events calendar (Mesquite, Bunkerville, Arizona Strip) | https://virginvalleyvoice.com/ (email signup on the home page) | simple | High |
| 49 | Patch AM Mesquite | Mesquite calendar | https://patch.com/nevada/mesquite-nv/join | simple | High |
| 50 | Patch AM Moapa Valley | Overton, Logandale, Moapa calendar | https://patch.com/nevada/moapa-valley-nv/join | simple | High |
| 51 | Mesa Valleys Progress | Moapa Valley weekly paper, events | https://mvprogress.com/ (newsletter form) | captcha; confirm the email list is free (the e-edition may be paid) | Medium |
| 52 | Visit Mesquite | Tourism events | https://www.visitmesquite.com/ (newsletter form, no email field visible to scripts) | bot-walled | Medium |

## 6. Central Utah: Utah County south edge, Juab, Sanpete, Sevier, Millard, Piute

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 53 | Patch AM Payson | Payson, Santaquin calendar | https://patch.com/utah/payson-ut/join | simple | Medium |
| 54 | Nephi City Notify Me | Nephi calendar and news | https://www.nephi.utah.gov/list.aspx?Mode=Subscribe | notify-me | High |
| 55 | Patch AM Nephi | Nephi, Levan, Mona calendar | https://patch.com/utah/nephi-ut/join | simple | High |
| 56 | Sanpete County Notify Me | County "Main Calendar" list (all Sanpete events) | https://www.sanpetecountyutah.gov/list.aspx?Mode=Subscribe | notify-me | High |
| 57 | Ephraim City Notify Me | Ephraim calendar, Snow College area | https://www.ephraim.gov/list.aspx?Mode=Subscribe | notify-me | High |
| 58 | Patch AM Ephraim, Manti, Mount Pleasant, Gunnison | Sanpete towns | https://patch.com/utah/ephraim-ut/join , https://patch.com/utah/manti-ut/join , https://patch.com/utah/mount-pleasant-ut/join , https://patch.com/utah/gunnison-ut/join | simple (4 signups) | Medium |
| 59 | Patch AM Richfield | Richfield, Sevier Valley Center | https://patch.com/utah/richfield-ut/join | simple | High |
| 60 | Patch AM Salina | Salina, north Sevier | https://patch.com/utah/salina-ut/join | simple | Medium |
| 61 | Millard County Tourism newsletter | Monthly events, Fillmore, Delta | https://visitmillardcounty.com/newsletter/ | captcha (form plugin supports payments; this form showed none, confirm in browser) | High |
| 62 | Patch AM Delta, Fillmore | Millard calendar | https://patch.com/utah/delta-ut/join , https://patch.com/utah/fillmore-ut/join | simple (2 signups) | Medium |
| 63 | Patch AM Junction, Marysvale | Piute County calendar | https://patch.com/utah/junction-ut/join , https://patch.com/utah/marysvale-ut/join | simple (2 signups) | Medium |

## 7. Eastern half: Wayne, Carbon, Emery, Grand, San Juan

| # | Source | Covers | Signup URL | Form | Priority |
|---|---|---|---|---|---|
| 64 | Capitol Reef Country (Wayne County tourism) | Torrey, Loa, Bicknell, Hanksville events | https://capitolreefcountry.com/ (newsletter form) | captcha | High |
| 65 | Entrada Institute | Torrey talks, StarFest, film and music festivals | https://www.entradainstitute.org/about-programs/ (newsletter form) | captcha | Medium |
| 66 | Patch AM Torrey, Loa | Wayne calendar | https://patch.com/utah/torrey-ut/join , https://patch.com/utah/loa-ut/join | simple (2 signups) | Medium |
| 67 | Patch AM Price | Price, Helper, Wellington calendar | https://patch.com/utah/price-ut/join | simple | High |
| 68 | ETV News (Emery County) | Emery and Carbon events listing and email | https://etvnews.com/ (email signup) | simple | High |
| 69 | Patch AM Castle Dale, Green River | Emery calendar | https://patch.com/utah/castle-dale-ut/join , https://patch.com/utah/green-river-ut/join | simple (2 signups) | Medium |
| 70 | Discover Moab newsletter | Moab events and festivals | https://www.discovermoab.com/moabnewsletter/ | captcha | High |
| 71 | Moab Sun News, "This Week in Moab" | Free weekly events roundup (Mondays) | https://moabsunnews.com/subscribe/ | simple (pick only "This Week in Moab") | High |
| 72 | Moab Arts newsletter (City of Moab) | Moab Arts and Recreation Center programs | https://moabarts.us2.list-manage.com/subscribe?id=654f6d64ff&u=3cc747465b7caffa854da8a38 | simple (Mailchimp) | Medium |
| 73 | Patch AM Moab | Moab calendar | https://patch.com/utah/moab-ut/join | simple | Medium |
| 74 | San Juan County Notify Me | County calendar (Monticello, Blanding, Bluff) | https://sanjuancountyut.gov/list.aspx?Mode=Subscribe | notify-me | High |
| 75 | Patch AM Monticello, Blanding, Bluff | San Juan calendar | https://patch.com/utah/monticello-ut/join , https://patch.com/utah/blanding-ut/join , https://patch.com/utah/bluff-ut/join | simple (3 signups) | Medium |

Checked and not usable: Sanpete Messenger e-edition (paid, $7 a month), San Juan Record (paid),
Carbon County tourism (takes event submissions at events@carbon.utah.gov but sends no newsletter),
Richfield Roundup (site did not load), Sevier County (no Notify Me page; the URL returns 404),
Iron County (no Notify Me page), Beaver City, Kanab City, Fredonia, Monticello city sites (no signup
found), Electric Theater and SGMT St. George (no email form found on the home page),
Lost City Museum Overton (no email signup), 435locals (account-based site, skipped).

## Summary

- 75 rows, 84 signups (Patch rows that list several towns need one signup per town).
- Priority: High 34, Medium 30, Low 11. Start with the High rows.
- Form types: simple 42, captcha 13, bot-walled 11, notify-me 8, check first 1 (The Insider). Kayenta Arts is "ask" (no form).
- Every signup is a browser form fill; none is scripted. Captcha and bot-walled pages may need
  Cannon (or the browser session) to complete them. "ask" sources need Cannon's OK before anyone is emailed.

## Getting mail to the pipeline

The Grok Bot inbox (pivottrue@mail.grokbot.com) is readable only through the bot's own email
tools (ListEmailInboxes, SearchEmailThreads, ReadEmailThread, ReadEmailAttachment). A headless
GitHub Action cannot call them, so the pipeline reads a folder instead: `newsletters/inbox/*.eml`
or `*.json` (format in `ona_pipeline/adapters/newsletter_inbox.py`). Options to fill that folder:

1. **Now (no new accounts): a daily Grok Bot routine** at about 6:00 AM Mountain reads new threads
   in pivottrue@mail.grokbot.com with ReadEmailThread/ReadEmailAttachment, writes one JSON file per
   message into `newsletters/inbox/` and commits it to the repo, ahead of the 6:17 pipeline run.
   Works with the address Cannon already approved. Needs the repo to exist and the routine to have
   push access.
2. **Recommended for production: Cloudflare Email Routing + an Email Worker** (free) on the domain
   Cannon owns, for example events@<domain>. The Worker receives each message and stores the raw
   MIME as an .eml in R2 (free tier) or commits it to the repo; the GitHub Action downloads new .eml
   files before the run. No mailbox to log in to, no password in CI. Requires the domain's DNS on
   Cloudflare. Signups can then use events@<domain>, or pivottrue can forward to it if forwarding is
   available.
3. **IMAP mailbox** (free Gmail or Zoho with an app password): `python -m ona_pipeline.inbox_export_imap`
   (read-only EXAMINE, idempotent .eml files, credentials only from Actions secrets). Needs a new
   mailbox account, so not done in this job.
4. Forwarding services (ImprovMX free tier) into option 2 or 3 if the domain stays off Cloudflare.

## Where an LLM extraction step plugs in

`newsletter_inbox.llm_extract()` is a disabled hook. It would run only on messages where the
deterministic passes (ics attachment, JSON-LD, date patterns) found nothing, for example newsletters
that are mostly images or prose. Anything it returns goes through the same checks: the date text must
appear verbatim in the email and parse with the same date rules, the link must be a real, non-tracking
URL from the email (or the newsletter's web version), and the area filter still applies. Items stay
pending. It needs an API key, which this job did not create.

## Status notes (Nov 4, 2026, 10:25 AM MST)

- Source list: done, 75 rows / 84 signups across 7 regions. URLs checked by script on Nov 4; none signed up.
- Adapter `newsletter_inbox.py`: done, registered as source `newsletters` (priority 30), reads an empty
  folder today (0 events). `tests/test_newsletter_inbox.py` passes 18 of 18 checks on hand-written TEST fixtures.
  Bulk approval is disabled for it in `review.py` and the review UI.
- Area filters (`geo.py`): widened to the south half of Utah, northern AZ and the NV edge. Tested in a scratch
  folder (/tmp/ona_full) first: +13 visible events (Moab 7, Green River 6, Sevier 1, from Utah State Parks),
  no false matches found; remaining drops are northern Utah parks (Antelope Island, Willard Bay...).
  The live data folder was regenerated at 09:53 with the old area rules; the next normal run picks up the new ones.
- Fixed: Washington City scraper ids changed on every page load; ids now come from date, time and title.
