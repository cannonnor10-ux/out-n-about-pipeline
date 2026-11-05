# Review screen (local only)

    cd /workspace/ona/pipeline/review_ui
    ../.venv/bin/pip install flask          # once
    ../.venv/bin/python app.py              # http://127.0.0.1:5055 , uses ../data (the real state)

    # point it at a copy instead (shows a "Sample review state" bar):
    ONA_DATA_DIR=/workspace/ona/app/sample-data PORT=5056 ../.venv/bin/python app.py

- Lists events from data/events.json. Filters: status (pending by default), source,
  town, category, civic meetings (hide, show, only) and a title or venue search.
- Each card shows the date and time in the event's time zone, venue and town, source
  (and any sources it was merged from) and the Original link.
- Approve, Reject, change category (saves on change) and Bulk approve a source
  (skips civic meetings unless ticked, asks for confirmation).
- All writes go through ona_pipeline.review, the same code and the same
  review_state.json as the CLI, and each one regenerates events_public.json.
  Category edits are stored in review_state.json and survive pipeline runs.
- Binds to 127.0.0.1 only. No login, so it must not be exposed as is.
