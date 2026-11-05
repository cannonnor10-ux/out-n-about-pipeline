# Schedule (weekly run on the box, Sundays; GitHub cron disabled)

Target cadence: once a day, early morning Mountain time (Cannon's call, Nov 3, 2026), at minute 17 to
avoid top-of-hour load on source sites. All cron times are UTC because Vercel Cron and GitHub
Actions both use UTC, and Utah shifts between MST (UTC-7) and MDT (UTC-6):

    cron: "17 13 * * *"       # 6:17 AM MST (early Nov to mid Mar), 7:17 AM MDT (mid Mar to early Nov)
    cron: "17 12 * * *"       # 5:17 AM MST, 6:17 AM MDT (pick this one to be at 6 AM in summer)

A run takes about 6 to 10 minutes: about 3 minutes to fetch 19 sources (polite per-host delays,
LibCal and Brian Head ask for a 10 second crawl delay) and the rest for link checks. Link results
that were OK within 24 hours (7 days for hosts with a long crawl delay) are reused, and each host
gets at most 7 minutes of link checking per run, so runs stay bounded as sources grow.

After the ingest, the site build runs in the same workflow (see PLAN-real-data.md), so the site
refreshes once a day too. A "Publish now" button in the review UI can trigger an extra build at any time.

## Option A: GitHub Actions (recommended for the Python pipeline)

See deploy-examples/github-actions-events.yml. It runs the pipeline, then commits
data/events_public.json or uploads it to storage. The review state
(data/review_state.json) must persist between runs, so either commit it to the
repo or move it to the database (Supabase) once the site has one.

## Option B: Vercel Cron

Vercel Cron calls an HTTP route on a schedule (Hobby plans allow daily crons, which now fits).
Vercel Python functions have time limits, so the cron route should only trigger the job (for example
a GitHub Actions workflow_dispatch) or the pipeline should be ported to a Node route that
writes to the database. Example vercel.json:

    { "crons": [ { "path": "/api/cron/ingest-events", "schedule": "17 13 * * *" } ] }

Nothing here has been installed, deployed or scheduled.

## Weekly Sunday run (Nov 5, 2026, Cannon: "once a week on Sunday mornings")
- Chosen cron: "17 13 * * 0" = Sundays 6:17 AM MST in winter, 7:17 AM MDT in summer. ("17 12 * * 0" would be 5:17 AM MST / 6:17 AM MDT.)
- Draft workflow: deploy-examples/github-actions-weekly.yml (events only; hikes as committed prebuilt data; demo build with ONA_DEMO_AUTO_APPROVE=1; deploy only if shoot_and_verify passes fully).
- INSTALLED: private repo https://github.com/cannonnor10-ux/out-n-about-pipeline, .github/workflows/weekly-events.yml, cron "17 13 * * 0" plus workflow_dispatch (Actions tab, Run workflow).
- Secrets (Actions): VERCEL_TOKEN, NPS_API_KEY, RIDB_API_KEY, SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY (only to pull human review decisions).
- First successful run: 41999347405 (Nov 5, about 40 min), deployed dpl_8pm31KhRaSnGRnUrpc5eiZ1X1k13.
- Blocked from GitHub runners: greater-zion and santa-clara (403), page-chamber (429), cedar-city (sometimes times out). run.py keeps their last good upcoming events (carried_over).
- Steps: pull Supabase decisions, ./run.sh, demo build with ONA_DEMO_AUTO_APPROVE=1, empty build, shoot_and_verify (all checks must pass), secret scan of dist, event count guard (>= 80% of last run), deploy_vercel.py, commit pipeline data back (review state, caches, events).
- Code paths expect /workspace/ona, so the job symlinks it to the checkout. Share images are cached with actions/cache. Box changes to code must be copied into the repo (/workspace/ona-pipeline-repo) and pushed.

## Weekly run moved to the box (Nov 5, 2026, Cannon approved)
- GitHub cron is disabled (workflow_dispatch kept for a manual fallback). Reason: GitHub runners get 403 from greater-zion and santa-clara and 429 from page-chamber. From the box all three load.
- Script: /workspace/ona-pipeline-repo/pipeline/run_weekly_local.sh (also linked at /workspace/ona/pipeline/run_weekly_local.sh).
- Source of truth: the git working copy /workspace/ona-pipeline-repo. Each run does git pull, copies all tracked files into /workspace/ona (the runtime dir the code expects), runs there, then copies refreshed data back, commits and pushes. Edit code in the repo copy, not in /workspace/ona, or it gets overwritten.
- Steps: pull Supabase review decisions, ./run.sh (failed sources keep last good events), demo build with ONA_DEMO_AUTO_APPROVE=1 plus empty build, shoot_and_verify (all checks must pass), secret scan of dist, 80% visible-event guard, deploy_vercel.py (3 tries), commit and push data.
- Secrets come from /workspace/ona/.secrets/env and the box VERCEL_TOKEN; logs are redacted.
- Log: /workspace/ona/pipeline/logs/weekly-YYYYMMDD.log. A lock file stops two runs at once.
- Run by hand: bash /workspace/ona-pipeline-repo/pipeline/run_weekly_local.sh   (add --no-deploy to skip the deploy)
- Takes about 35 to 50 minutes. First box run Nov 5: 88/88 checks, 1151 visible events, deployed dpl_2MqZmj5tNC9U36eu7GUC7ur3dzXG (rollback dpl_8pm31KhRaSnGRnUrpc5eiZ1X1k13).

## Live auto-approve (Nov 5, 2026, Carrol via Cannon; branch live-auto-approve, not merged)
- Switch renamed to ONA_AUTO_APPROVE=1 (ONA_DEMO_AUTO_APPROVE=1 still works as an alias). New records use mode "auto"; older "auto_demo" records are treated the same.
- Holds kept: content keyword check (adult, alcohol, drugs, gambling as a service or brand), flagged locations, duplicates, civic or out of scope, hike quality rules. Held items wait for a person on the review site.
- Human decisions win: each run copies the real review state (pulled from Supabase) and never overrides an approve or reject made by a person, so a hide or reject sticks every week.
- Visitor wording: item pages say "Added automatically. Spot something off? Let us know." The top banner says "Preview" instead of "Demo data".

## Public build (Nov 5, 2026, Cannon approved go-live)
- live-auto-approve and map-location-sheet merged into main.
- run_weekly_local.sh and the manual GitHub workflow now build with `build.py --public` (auto-approved content, no demo UI, no sample businesses, indexable). ONA_AUTO_APPROVE=1 stays on, keyword holds stay on, human decisions pulled from Supabase still win.
- "Let us know" on item pages links to the Out N About Instagram.
- Still on the vercel.app address until Cannon gives the custom domain (then change --site-url and add the domain in Vercel).
