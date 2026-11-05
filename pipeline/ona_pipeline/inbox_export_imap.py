"""Inbound mail step (option B in NEWSLETTER-SOURCES.md): copy new messages from an IMAP
mailbox into newsletters/inbox/ as .eml files for the newsletter_inbox adapter.

    ONA_IMAP_HOST=imap.example.com ONA_IMAP_USER=... ONA_IMAP_PASSWORD=... \\
        .venv/bin/python -m ona_pipeline.inbox_export_imap [--folder INBOX] [--days 21]

Read-only: opens the mailbox with EXAMINE (never marks, moves or deletes mail). Credentials
come only from the environment (GitHub Actions secrets) and are never printed. Files are
named by a hash of the Message-ID, so re-running is idempotent. Not tested against a live
server in this job (no mailbox credentials were created).
"""
import argparse
import email
import hashlib
import imaplib
import os
from datetime import datetime, timedelta

from .adapters.newsletter_inbox import DEFAULT_DIR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="INBOX")
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--out", default=os.environ.get("ONA_INBOX_DIR") or DEFAULT_DIR)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    host, user, pw = (os.environ[k] for k in ("ONA_IMAP_HOST", "ONA_IMAP_USER", "ONA_IMAP_PASSWORD"))
    since = (datetime.now() - timedelta(days=a.days)).strftime("%d-%b-%Y")
    new = 0
    with imaplib.IMAP4_SSL(host) as M:
        M.login(user, pw)
        M.select(a.folder, readonly=True)
        _, data = M.search(None, "SINCE", since)
        for num in data[0].split():
            _, msg = M.fetch(num, "(BODY.PEEK[])")
            raw = msg[0][1]
            mid = email.message_from_bytes(raw).get("Message-ID") or hashlib.sha1(raw).hexdigest()
            path = os.path.join(a.out, hashlib.sha1(mid.encode()).hexdigest()[:16] + ".eml")
            if not os.path.exists(path):
                with open(path, "wb") as f:
                    f.write(raw)
                new += 1
    print(f"exported {new} new message(s) to {a.out}")


if __name__ == "__main__":
    main()
