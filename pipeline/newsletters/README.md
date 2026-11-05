# Newsletter inbox (for the newsletter_inbox adapter)

- `inbox/` holds the messages the inbound mail step exports (`*.eml` or `*.json`). Keep it out of git if the repo is public; the messages are addressed to the project inbox.
- `senders.json` maps a sender address or domain to a label, default town and listing page.
- Test fixtures are in `../tests/fixtures/newsletters/`, never here.
