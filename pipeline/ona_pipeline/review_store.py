"""Shared review store. Supabase (Postgres + RLS) when SUPABASE_URL is set, else the local JSON files.

The review screen writes each decision with the signed-in reviewer's own access token (RLS checks the allowlist).
The daily pipeline pulls the latest decisions with SUPABASE_SERVICE_KEY (server only, never in the site)
and applies them to the local review_state files before building:
    python -m ona_pipeline.review_store pull
"""
import os
import sys
import time

import requests

RETRY_STATUSES = {408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524}
AUTH_STATUSES = {401, 403}


class ReviewStoreUnavailable(RuntimeError):
    """Transient or paused-project failure after retries. Callers may keep local review state."""


class ReviewStoreAuthError(RuntimeError):
    """Supabase refused the configured credentials."""


def configured():
    return bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_ANON_KEY"))


def _base():
    return os.environ["SUPABASE_URL"].rstrip("/")


def _sleep(attempt):
    time.sleep(min(20, 2 * (attempt + 1)))


def _request(method, url, retries=4, **kw):
    """HTTP with retries for SSL/connection blips and 5xx. Never logs headers or keys."""
    last = None
    kw.setdefault("timeout", 60)
    for i in range(retries + 1):
        try:
            r = requests.request(method, url, **kw)
            if r.status_code in AUTH_STATUSES:
                raise ReviewStoreAuthError(f"review store refused the request ({r.status_code})")
            if r.status_code in RETRY_STATUSES or r.status_code >= 500:
                last = ReviewStoreUnavailable(f"review store HTTP {r.status_code}")
                _sleep(i)
                continue
            return r
        except (ReviewStoreAuthError, ReviewStoreUnavailable):
            raise
        except requests.RequestException as e:
            last = ReviewStoreUnavailable(f"review store {type(e).__name__}")
            _sleep(i)
    raise last or ReviewStoreUnavailable("review store request failed")


def push(kind, item_id, status, note, access_token):
    r = _request("POST", _base() + "/rest/v1/review_decisions",
                 json={"kind": kind, "item_id": item_id, "status": status, "note": note},
                 headers={"apikey": os.environ["SUPABASE_ANON_KEY"], "Authorization": "Bearer " + access_token,
                          "Content-Type": "application/json", "Prefer": "return=minimal"}, timeout=30)
    if r.status_code not in (200, 201, 204):
        raise RuntimeError(f"review store refused the decision ({r.status_code})")


def latest(token=None):
    key = os.environ.get("SUPABASE_SERVICE_KEY") if token is None else os.environ["SUPABASE_ANON_KEY"]
    auth = token or key
    r = _request("GET", _base() + "/rest/v1/review_latest", params={"select": "*"},
                 headers={"apikey": key, "Authorization": "Bearer " + auth}, timeout=60)
    if r.status_code != 200:
        raise ReviewStoreUnavailable(f"review store HTTP {r.status_code}")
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
        try:
            pull()
        except ReviewStoreUnavailable as e:
            print(f"review store unavailable: {e}", file=sys.stderr)
            sys.exit(2)
        except ReviewStoreAuthError as e:
            print(str(e), file=sys.stderr)
            sys.exit(1)
