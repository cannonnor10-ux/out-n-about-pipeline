# Out N About app prototype (local only)

> **v2 demo site:** see [DEMO.md](DEMO.md) for how to run it, what is real vs sample, and known gaps.
> `./run_demo.sh` builds and serves it on port 8090. Tests: `python3 tests/shoot_and_verify.py`.
> The notes below describe the v1 prototype.

A static, phone-first prototype of the approved v1 layouts (Home, Events list with
date strip and chips, Event detail sheet, Saved), built from the pipeline's
approved events. Nothing is deployed.

## Run it

    cd /workspace/ona/app
    # 1) sample data for testing (a COPY of the review state, real state untouched)
    /workspace/ona/pipeline/.venv/bin/python scripts/make_sample_state.py
    /workspace/ona/pipeline/.venv/bin/python build.py --data sample-data/events_public.json --sample
    python3 -m http.server 8090 -d dist          # open http://localhost:8090

    # real approved events (today this is 0, so it shows the empty state)
    /workspace/ona/pipeline/.venv/bin/python build.py --out dist-real
    python3 -m http.server 8092 -d dist-real

Use a local server (not file://) so Saved can use localStorage.
In production the build would run right after each pipeline run (once a day, about 6 AM Mountain).

## How it works

- build.py reads events_public.json, keeps only approved, non-civic, not-yet-ended
  events, and formats every date and time in the event's own time zone
  (America/Denver, America/Phoenix labeled "MST (Arizona)", America/Los_Angeles
  labeled Nevada). The strings go straight into the HTML, so a phone in any time
  zone sees the same times and there is no UTC flash before scripts load.
- assets/app.js only filters, opens the sheet and handles actions:
  - Save: localStorage key `ona.saved.v1` (id plus a copy of title, date, place, url so
    Saved still shows an item that drops out of the feed, marked "No longer listed")
  - Calendar: builds an .ics in the browser with UTC DTSTART and DTEND, the source URL
    and the venue
  - Directions: Google Maps directions link to the venue (or lat/lon when the feed has it)
  - Share: Web Share API with the original source URL, or copy the link when sharing
    is not available
- Deep links: `events.html#e=<id>` opens a sheet, `#when=weekend`, `#cat=music`, `#search`.
- Every screen built with `--sample` carries a yellow "Sample review state" tag.

## Files

| Path | What |
|---|---|
| build.py | Static builder |
| src/assets/app.css, app.js | Styles (brand tokens from design/v1) and behavior |
| src/assets/fonts/, logo-circle.png | Fraunces, Inter, logo badge |
| scripts/make_sample_state.py | Copies events.json and review_state.json to sample-data/ and approves 6 Tuacahn and 10 Greater Zion events there |
| sample-data/ | The test copy (events.json, review_state.json, events_public.json) |
| dist/ | Built app from sample data. dist-empty/ is built from an empty file. dist-real/ from the real state |
| tests/shoot_and_verify.py | Renders 390x844 screenshots at 2x and runs the checks |
| screenshots/ | PNGs plus checks.json |
| COMPARISON.md | Differences from the approved mockups |

## Tests

Start the two static servers (8090 on dist, 8091 on dist-empty) and the review
screen on 5056 pointed at the sample copy, then:

    python3 tests/shoot_and_verify.py      # uses the box's Playwright and /usr/bin/google-chrome
