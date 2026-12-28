# Schedule (weekly GitHub Actions run, Sundays)

Target cadence: once a week on Sunday mornings, Mountain time (Cannon, Nov 5, 2026), at minute 17 to
avoid top-of-hour load on source sites. All cron times are UTC because GitHub Actions uses UTC, and
Utah shifts between MST (UTC-7) and MDT (UTC-6):

    cron: "17 13 * * 0"       # Sundays 6:17 AM MST (early Nov to mid Mar), 7:17 AM MDT (mid Mar to early Nov)

A run takes about 35 to 50 minutes: fetch sources (polite per-host delays, LibCal and Brian Head ask
for a 10 second crawl delay), link checks, public build, verification, then deploy.

GitHub Actions owns the weekly refresh and the Vercel deploy, so a missing Grok Bot session or token
balance cannot stop the site from updating. `workflow_dispatch` stays available for a manual run.

## GitHub Actions (source of truth)

Installed in the private repo https://github.com/cannonnor10-ux/out-n-about-pipeline:

| Workflow | File | When |
|---|---|---|
| weekly-events | `.github/workflows/weekly-events.yml` | Sundays 13:17 UTC, plus workflow_dispatch |
| supabase-keepalive | `.github/workflows/supabase-keepalive.yml` | Every 3rd day of the month at 14:17 UTC, plus workflow_dispatch |

Secrets (Actions): `VERCEL_TOKEN`, `NPS_API_KEY`, `RIDB_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`.
The service key is used only to pull human review decisions and to keep the free-tier project awake. It is never written into the site.

Weekly steps: pull Supabase decisions (retries on SSL/5xx; if Supabase is briefly unreachable the run continues with the committed `review_state.json`), `./run.sh`, public build with `ONA_AUTO_APPROVE=1`, empty build, `shoot_and_verify` (all checks must pass), secret scan of dist, event count guard (>= 80% of last run), `deploy_vercel.py` (3 tries, SSL poll retries), commit pipeline data back.

Code paths expect `/workspace/ona`, so the job symlinks it to the checkout. Share images are cached with actions/cache.

Chosen cron: `"17 13 * * 0"` = Sundays 6:17 AM MST in winter, 7:17 AM MDT in summer.

## Source blocking on GitHub runners

Some public calendars treat datacenter IPs differently from a home or box connection:

- `greater-zion` and `santa-clara`: Cloudflare challenge (403 / "Just a moment...") to plain HTTP and to headless Chromium from datacenter IPs.
- `page-chamber`: 429 if requested too quickly. The fetcher honors Retry-After and backs off; a later retry often succeeds.
- `utah-state-parks`: nginx 403 to plain HTTP from datacenter IPs. Headless Chromium can load the same public JSON.
- `hurricane`: occasional HTTP 500 on the CivicPlus RSS fallback. Discovery is retried before RSS, and RSS failure retries discovery once more.

`util.get` retries 429/5xx, then tries Chromium when HTTP is blocked. If a source still fails, `run.py` keeps that source's last good upcoming events (`carried_over`) so one blocked calendar does not empty it from the site. Those carried-over listings go stale until the source is reachable again.

## Free-tier Supabase pause

The `out-n-about` free-tier project pauses after 7 days of inactivity. A paused project made `review_store pull` fail on Dec 13, 20 and 27, 2026, which stopped the weekly refresh at the first step.

`supabase-keepalive.yml` makes a simple authenticated REST read every 3 days so the project stays active. If the project is already paused, restore it in the Supabase dashboard first; the keepalive cannot unpause it. After a restore, run **supabase-keepalive** once, then **weekly-events**.

## Box runner (manual fallback)

The Nov 5 box script `pipeline/run_weekly_local.sh` is kept as a manual fallback if Actions is unavailable. It is no longer the weekly owner. GitHub cron was disabled on Nov 5 because of the 403/429 sources above; carry-over plus the fetch retries now keep a GitHub run safe to schedule again.

## Live auto-approve (Nov 5, 2026)

- Switch: `ONA_AUTO_APPROVE=1` (`ONA_DEMO_AUTO_APPROVE=1` still works as an alias). New records use mode `"auto"`.
- Holds kept: content keyword check, flagged locations, duplicates, civic or out of scope, hike quality rules.
- Human decisions win: each run copies the real review state (pulled from Supabase when it is reachable) and never overrides an approve or reject made by a person.

## Public build (Nov 5, 2026)

- Weekly workflow builds with `build.py --public` (auto-approved content, no demo UI, no sample businesses, indexable).
- Still on the vercel.app address until a custom domain is added (then change `--site-url` and add the domain in Vercel).

## Option B: Vercel Cron (not used)

Vercel Cron is not the owner of this job. The Python pipeline, Playwright verification and Vercel file deploy run on GitHub Actions.
