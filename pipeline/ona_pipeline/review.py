"""Review queue. State lives in data/review_state.json, keyed by event id.

New ids start as pending. Decisions survive re-runs because ids are stable
(source + source event id).

  python -m ona_pipeline.review list [--status pending] [--source tuacahn] [--town Kanab] [--limit 50] [--civic]
  python -m ona_pipeline.review approve ID [ID ...]
  python -m ona_pipeline.review reject ID [ID ...] [--note "reason"]
  python -m ona_pipeline.review approve-source tuacahn      (bulk, for trusted sources)
  python -m ona_pipeline.review reset ID [ID ...]           (back to pending)
  python -m ona_pipeline.review stats
"""
import argparse
import json
import os
import sys
from collections import Counter

from . import util

# ONA_DATA_DIR lets a test point the CLI and the review screen at a copy of the data
DATA = os.environ.get("ONA_DATA_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STATE = os.path.join(DATA, "review_state.json")
EVENTS = os.path.join(DATA, "events.json")
STATUSES = ("pending", "approved", "rejected")
NO_BULK_APPROVE = {"newsletters"}  # items parsed from email always get a human look, one at a time


def load_state():
    if os.path.exists(STATE):
        with open(STATE) as f:
            return json.load(f)
    return {}


def save_state(st):
    os.makedirs(DATA, exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def apply_state(events, st):
    """Attach review_status; register new ids as pending. Returns count of new ids."""
    new = 0
    for ev in events:
        rec = st.get(ev["id"])
        if rec is None:
            st[ev["id"]] = {"status": "pending", "first_seen": util.iso(util.now_utc()), "title": ev["title"],
                            "source": ev["source"]}
            new += 1
            rec = st[ev["id"]]
        _apply_rec(ev, rec)
    return new


CATEGORIES = ["music", "theater-arts", "festival", "market", "outdoors", "sports", "family-kids",
              "food-drink", "learning", "holiday", "community", "civic"]


def _apply_rec(ev, rec):
    ev["review_status"] = rec["status"]
    ev["review_mode"] = rec.get("mode", "human") if rec["status"] != "pending" else None  # "auto" (or older "auto_demo") = auto-approve switch, not a person
    if rec.get("note"):
        ev["review_note"] = rec["note"]
    if rec.get("category"):
        ev.setdefault("category_auto", ev.get("category_auto") or ev["category"])
        ev["category"] = rec["category"]
        ev["category_edited"] = True


def _events():
    with open(EVENTS) as f:
        return json.load(f)["events"]


def _set(ids, status, note=None):
    st = load_state()
    for i in ids:
        if i not in st:
            print(f"unknown id: {i}", file=sys.stderr)
            continue
        st[i]["status"] = status
        st[i].pop("mode", None)
        st[i]["reviewed_at"] = util.iso(util.now_utc())
        if note:
            st[i]["note"] = note
        print(f"{i} -> {status}")
    save_state(st)
    _rewrite_status(st)


def _rewrite_status(st):
    if not os.path.exists(EVENTS):
        return
    with open(EVENTS) as f:
        doc = json.load(f)
    for ev in doc["events"]:
        if ev["id"] in st:
            _apply_rec(ev, st[ev["id"]])
    with open(EVENTS, "w") as f:
        json.dump(doc, f, indent=1)
    pub = [e for e in doc["events"] if e["review_status"] == "approved" and not e["hidden_by_default"]]
    tmp = os.path.join(DATA, "events_public.json.tmp")
    with open(tmp, "w") as f:
        json.dump({"generated_at": doc["generated_at"], "regenerated_at": util.iso(util.now_utc()),
                   "count": len(pub), "events": pub}, f, indent=1)
    os.replace(tmp, os.path.join(DATA, "events_public.json"))
    return len(pub)


def set_category(event_id, category):
    if category not in CATEGORIES:
        raise ValueError(f"unknown category {category}")
    st = load_state()
    if event_id not in st:
        raise KeyError(event_id)
    st[event_id]["category"] = category
    st[event_id]["category_edited_at"] = util.iso(util.now_utc())
    save_state(st)
    _rewrite_status(st)


def set_status(ids, status, note=None):
    """Shared by the CLI and the review screen. Returns ids that were updated."""
    if status not in STATUSES:
        raise ValueError(status)
    st = load_state()
    done = []
    for i in ids:
        if i in st:
            st[i]["status"] = status
            st[i]["reviewed_at"] = util.iso(util.now_utc())
            if note:
                st[i]["note"] = note
            done.append(i)
    save_state(st)
    _rewrite_status(st)
    return done


def regenerate():
    return _rewrite_status(load_state())


def main(argv=None):
    ap = argparse.ArgumentParser(prog="review")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("--status", default="pending", choices=STATUSES + ("all",))
    ls.add_argument("--source")
    ls.add_argument("--town")
    ls.add_argument("--civic", action="store_true", help="include civic meetings")
    ls.add_argument("--limit", type=int, default=40)
    cs = sub.add_parser("category")
    cs.add_argument("id")
    cs.add_argument("category", choices=CATEGORIES)
    for name in ("approve", "reject", "reset"):
        p = sub.add_parser(name)
        p.add_argument("ids", nargs="+")
        p.add_argument("--note")
    bs = sub.add_parser("approve-source")
    bs.add_argument("source")
    bs.add_argument("--include-civic", action="store_true")
    sub.add_parser("stats")
    a = ap.parse_args(argv)

    if a.cmd == "list":
        n = 0
        for ev in _events():
            if a.status != "all" and ev["review_status"] != a.status:
                continue
            if a.source and ev["source"] != a.source:
                continue
            if a.town and (ev["town"] or "").lower() != a.town.lower():
                continue
            if ev["is_civic"] and not a.civic:
                continue
            print(f"{ev['id']}  {ev['start'][:16]:16}  {ev['town'] or '-':22.22}  {ev['title'][:60]}\n    {ev['url']}")
            n += 1
            if n >= a.limit:
                break
        print(f"({n} shown)")
    elif a.cmd in ("approve", "reject"):
        _set(a.ids, "approved" if a.cmd == "approve" else "rejected", a.note)
    elif a.cmd == "category":
        set_category(a.id, a.category)
        print(f"{a.id} category -> {a.category}")
    elif a.cmd == "reset":
        _set(a.ids, "pending")
    elif a.cmd == "approve-source":
        if a.source in NO_BULK_APPROVE:
            sys.exit(f"{a.source}: bulk approval is disabled; approve newsletter items one by one")
        ids = [e["id"] for e in _events() if e["source"] == a.source and e["review_status"] == "pending"
               and (a.include_civic or not e["is_civic"])]
        _set(ids, "approved", note=f"bulk approved source {a.source}")
    elif a.cmd == "stats":
        c = Counter((e["source"], e["review_status"]) for e in _events())
        for (s, r), n in sorted(c.items()):
            print(f"{s:20} {r:9} {n}")


if __name__ == "__main__":
    main()
