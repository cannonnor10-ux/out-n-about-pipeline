"""Hike review queue, same rules as events: new ids start pending, decisions survive re-runs.

  python -m hikes.review stats
  python -m hikes.review list [--status pending] [--limit 50]
  python -m hikes.review approve ID [ID ...] [--note ...]
  python -m hikes.review reject ID [ID ...] [--note ...]
  python -m hikes.review reset ID [ID ...]
ONA_HIKES_DATA_DIR points at a copy (the demo uses app/demo-data/hikes). No bulk approve: one id at a time,
or a list of ids a person picked.
"""
import argparse
import json
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def data_dir():
    return os.environ.get("ONA_HIKES_DATA_DIR") or os.path.join(HERE, "data")


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def load_state(d=None):
    f = os.path.join(d or data_dir(), "review_state.json")
    return json.load(open(f)) if os.path.exists(f) else {}


def save_state(st, d=None):
    d = d or data_dir()
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, "review_state.json.tmp")
    json.dump(st, open(tmp, "w"), indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(d, "review_state.json"))


def apply_state(recs, st):
    new = 0
    for r in recs:
        if r["id"] not in st:
            st[r["id"]] = {"status": "pending", "first_seen": _now(), "name": r["name"]}
            new += 1
        r["review_status"] = st[r["id"]]["status"]
        r["review_mode"] = st[r["id"]].get("mode", "human") if st[r["id"]]["status"] != "pending" else None
        if st[r["id"]].get("note"):
            r["review_note"] = st[r["id"]]["note"]
    return new


def write_public(d=None):
    d = d or data_dir()
    doc = json.load(open(os.path.join(d, "hikes.json")))
    st = load_state(d)
    apply_state(doc["hikes"], st)
    json.dump(doc, open(os.path.join(d, "hikes.json"), "w"))
    pub = [h for h in doc["hikes"] if h["review_status"] == "approved" and not h["hidden_by_default"]]
    tmp = os.path.join(d, "hikes_public.json.tmp")
    json.dump({"generated_at": doc["generated_at"], "attribution": doc["attribution"], "count": len(pub), "hikes": pub}, open(tmp, "w"))
    os.replace(tmp, os.path.join(d, "hikes_public.json"))
    return len(pub)


def set_status(ids, status, note=None, d=None):
    st = load_state(d)
    done = []
    for i in ids:
        if i not in st:
            print("unknown id:", i, file=sys.stderr)
            continue
        st[i].update(status=status, reviewed_at=_now())
        st[i].pop("mode", None)
        if note:
            st[i]["note"] = note
        done.append(i)
    save_state(st, d)
    write_public(d)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["stats", "list", "approve", "reject", "reset"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--status")
    ap.add_argument("--note")
    ap.add_argument("--limit", type=int, default=50)
    a = ap.parse_args()
    if a.cmd == "stats":
        print(dict(Counter(v["status"] for v in load_state().values())))
    elif a.cmd == "list":
        doc = json.load(open(os.path.join(data_dir(), "hikes.json")))
        for h in doc["hikes"]:
            if a.status and h.get("review_status") != a.status:
                continue
            print(h["id"], h.get("review_status"), h["quality"]["score"], "HIDDEN" if h["hidden_by_default"] else "", h["name"], "|", h["town"])
            a.limit -= 1
            if a.limit <= 0:
                break
    else:
        st = {"approve": "approved", "reject": "rejected", "reset": "pending"}[a.cmd]
        for i in set_status(a.ids, st, a.note):
            print(i, "->", st)


if __name__ == "__main__":
    main()
