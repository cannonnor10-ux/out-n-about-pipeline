"""Shared review store. Supabase (Postgres + RLS) when SUPABASE_URL is set, else the local JSON files.

The review screen writes each decision with the signed-in reviewer's own access token (RLS checks the allowlist).
The daily pipeline pulls the latest decisions with SUPABASE_SERVICE_KEY (server only, never in the site)
and applies them to the local review_state files before building:
    python -m ona_pipeline.review_store pull
"""
import os
import sys

import requests


def configured():
    return bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_ANON_KEY"))


def _base():
    return os.environ["SUPABASE_URL"].rstrip("/")


def push(kind, item_id, status, note, access_token):
    r = requests.post(_base() + "/rest/v1/review_decisions", json={"kind": kind, "item_id": item_id, "status": status, "note": note},
                      headers={"apikey": os.environ["SUPABASE_ANON_KEY"], "Authorization": "Bearer " + access_token,
                               "Content-Type": "application/json", "Prefer": "return=minimal"}, timeout=30)
    if r.status_code not in (200, 201, 204):
        raise RuntimeError(f"review store refused the decision ({r.status_code})")


def latest(token=None):
    key = os.environ.get("SUPABASE_SERVICE_KEY") if token is None else os.environ["SUPABASE_ANON_KEY"]
    auth = token or key
    r = requests.get(_base() + "/rest/v1/review_latest", params={"select": "*"},
                     headers={"apikey": key, "Authorization": "Bearer " + auth}, timeout=60)
    r.raise_for_status()
    return r.json()


def pull():
    from . import review as ev_review
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from hikes import review as hk_review
    rows = latest()
    ev = ev_review.load_state()
    hk = hk_review.load_state()
    n = 0
    for row in rows:
        st = ev if row["kind"] == "event" else hk if row["kind"] == "hike" else None
        if st is not None and row["item_id"] in st:
            st[row["item_id"]].pop("mode", None)
            st[row["item_id"]].update(status=row["status"], reviewed_at=row["decided_at"], reviewer=row["reviewer_email"],
                                      **({"note": row["note"]} if row.get("note") else {}))
            n += 1
    ev_review.save_state(ev)
    ev_review._rewrite_status(ev)
    hk_review.save_state(hk)
    hk_review.write_public()
    print(f"applied {n} decisions from the shared store")


if __name__ == "__main__":
    if sys.argv[1:] == ["pull"]:
        pull()
