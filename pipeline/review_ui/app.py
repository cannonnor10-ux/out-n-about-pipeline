"""Out N About review screen. Local only.

    ../.venv/bin/python app.py                 # http://127.0.0.1:5055 , real data/review_state.json
    ONA_DATA_DIR=/path/to/copy ../.venv/bin/python app.py   # point at a copy (shows a "Sample review state" tag)

Reads data/events.json and writes decisions through ona_pipeline.review, the same
code and the same review_state.json the CLI uses. Every change regenerates
events_public.json.
"""
import json
import re
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask, abort, jsonify, redirect, render_template, request, url_for  # noqa: E402

from ona_pipeline import display, review  # noqa: E402
from ona_pipeline.sources import SOURCES  # noqa: E402

DEFAULT_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
app = Flask(__name__)
import auth  # noqa: E402
from ona_pipeline import review_store  # noqa: E402
auth.init(app)


def record(kind, ids, status, note):
    """Shared store first (Supabase, as the signed-in reviewer), then the local state files."""
    if auth.mode() == "supabase":
        for i in ids:
            review_store.push(kind, i, status, note, auth.token())
    note = (note or "") + (f" (by {auth.reviewer()})" if auth.reviewer() else "")
    return note.strip() or None
LABELS = {s["name"]: s["label"] for s in SOURCES}
PAGE = 40


def load_events():
    with open(review.EVENTS) as f:
        evs = json.load(f)["events"]
    st = review.load_state()
    for e in evs:  # state file is the source of truth for status and category edits
        if e["id"] in st:
            review._apply_rec(e, st[e["id"]])
    return evs


def is_sample():
    return os.path.realpath(review.DATA) != os.path.realpath(DEFAULT_DATA)


@app.template_filter("when")
def when_filter(ev):
    return display.when(ev)


@app.route("/")
def index():
    evs = load_events()
    f = {k: request.args.get(k, "") for k in ("status", "source", "town", "category", "civic", "q")}
    f["status"] = f["status"] or "pending"
    f["civic"] = f["civic"] or "hide"
    limit = int(request.args.get("limit", PAGE))
    out = []
    for e in evs:
        if f["status"] != "all" and e["review_status"] != f["status"]:
            continue
        if f["source"] and e["source"] != f["source"]:
            continue
        if f["town"] and e["town"] != f["town"]:
            continue
        if f["category"] and e["category"] != f["category"]:
            continue
        if f["civic"] == "hide" and e["is_civic"]:
            continue
        if f["civic"] == "only" and not e["is_civic"]:
            continue
        if f["q"] and f["q"].lower() not in (e["title"] + " " + (e["venue"] or "")).lower():
            continue
        out.append(e)
    counts = Counter(e["review_status"] for e in evs)
    pending_by_source = Counter(e["source"] for e in evs if e["review_status"] == "pending" and not e["is_civic"])
    with open(os.path.join(review.DATA, "events_public.json")) as fh:
        public_count = json.load(fh).get("count", 0)
    return render_template(
        "index.html", events=out[:limit], total=len(out), limit=limit, f=f, counts=counts,
        sources=sorted({e["source"] for e in evs}), towns=sorted({e["town"] for e in evs if e["town"]}),
        categories=review.CATEGORIES, labels=LABELS, pending_by_source=pending_by_source,
        public_count=public_count, sample=is_sample(), data_dir=review.DATA)


def _wants_json():
    return request.headers.get("Accept", "").startswith("application/json")


@app.post("/decide")
def decide():
    ids = request.form.getlist("id")
    status = request.form.get("status")
    if status not in review.STATUSES or not ids:
        abort(400)
    note = record("event", ids, status, request.form.get("note") or None)
    done = review.set_status(ids, status, note=note)
    if _wants_json():
        return jsonify(ok=True, updated=done, status=status, public=_public_count())
    return redirect(request.form.get("next") or url_for("index"))


@app.post("/category")
def category():
    try:
        review.set_category(request.form["id"], request.form["category"])
    except (KeyError, ValueError) as ex:
        return (jsonify(ok=False, error=str(ex)), 400) if _wants_json() else abort(400)
    if _wants_json():
        return jsonify(ok=True, public=_public_count())
    return redirect(request.form.get("next") or url_for("index"))


@app.post("/bulk")
def bulk():
    src = request.form.get("source")
    if not src:
        abort(400)
    if src in review.NO_BULK_APPROVE:
        return redirect(url_for("index", status="pending", msg="Newsletter items are approved one by one"))
    include_civic = request.form.get("include_civic") == "1"
    ids = [e["id"] for e in load_events() if e["source"] == src and e["review_status"] == "pending"
           and (include_civic or not e["is_civic"])]
    note = record("event", ids, "approved", f"bulk approved source {src} in review screen")
    review.set_status(ids, "approved", note=note)
    return redirect(url_for("index", status="pending", msg=f"Approved {len(ids)} from {LABELS.get(src, src)}"))


# ---------------------------------------------------------------- hikes
from hikes import review as hreview  # noqa: E402
_HK = {"mtime": None, "doc": None}


def load_hikes():
    f = os.path.join(hreview.data_dir(), "hikes.json")
    m = os.path.getmtime(f)
    if _HK["mtime"] != m:
        _HK["doc"] = json.load(open(f))
        _HK["mtime"] = m
    hk = _HK["doc"]["hikes"]
    st = hreview.load_state()
    for h in hk:
        h["review_status"] = st.get(h["id"], {}).get("status", "pending")
    return hk


def route_svg(h, w=150, ht=100):
    g = h.get("geometry") or []
    if len(g) < 2:
        return ""
    la0, lo0, la1, lo1 = h["bbox"]
    import math
    k = math.cos(math.radians((la0 + la1) / 2))
    dx, dy = max((lo1 - lo0) * k, 1e-4), max(la1 - la0, 1e-4)
    s = min((w - 16) / dx, (ht - 16) / dy)
    ox, oy = (w - dx * s) / 2, (ht - dy * s) / 2
    pts = " ".join(f"{ox + (lo - lo0) * k * s:.1f},{ht - (oy + (la - la0) * s):.1f}" for la, lo in g)
    return f'<svg viewBox="0 0 {w} {ht}" width="{w}" height="{ht}" aria-hidden="true"><rect width="{w}" height="{ht}" fill="#f5ede1"/><polyline points="{pts}" fill="none" stroke="#b8461b" stroke-width="2.5"/></svg>'


app.jinja_env.globals["route_svg"] = route_svg


@app.route("/hikes")
def hikes_index():
    hk = load_hikes()
    f = {k: request.args.get(k, "") for k in ("status", "show", "town", "min", "q", "src")}
    f["status"] = f["status"] or "pending"
    f["show"] = f["show"] or "shown"
    limit = int(request.args.get("limit", PAGE))
    out = []
    for h in hk:
        if f["status"] != "all" and h["review_status"] != f["status"]:
            continue
        if f["show"] == "shown" and h["hidden_by_default"]:
            continue
        if f["show"] == "hidden" and not h["hidden_by_default"]:
            continue
        if f["town"] and h["town"] != f["town"]:
            continue
        if f["min"] and h["quality"]["score"] < int(f["min"]):
            continue
        if f["src"] and f["src"] not in {s["src"] for s in h["sources"]}:
            continue
        if f["q"] and f["q"].lower() not in " ".join(h["names"]).lower():
            continue
        out.append(h)
    counts = Counter(h["review_status"] for h in hk)
    with open(os.path.join(hreview.data_dir(), "hikes_public.json")) as fh:
        pub = json.load(fh).get("count", 0)
    real = os.path.realpath(hreview.data_dir()) == os.path.realpath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hikes", "data"))
    return render_template("hikes.html", hikes=out[:limit], total=len(out), limit=limit, f=f, counts=counts, public_count=pub,
                           towns=sorted({h["town"] for h in hk if h["town"]}), sample=not real, data_dir=hreview.data_dir(),
                           hidden_n=sum(h["hidden_by_default"] for h in hk))


@app.post("/hikes/decide")
def hikes_decide():
    ids = request.form.getlist("id")
    status = request.form.get("status")
    if status not in ("pending", "approved", "rejected") or not ids or len(ids) > 1:
        abort(400)  # one hike at a time, a person looks at each
    note = record("hike", ids, status, request.form.get("note") or None)
    done = hreview.set_status(ids, status, note=note)
    with open(os.path.join(hreview.data_dir(), "hikes_public.json")) as fh:
        pub = json.load(fh).get("count", 0)
    if _wants_json():
        return jsonify(ok=True, updated=done, status=status, public=pub)
    return redirect(request.form.get("next") or url_for("hikes_index"))


# ---------------------------------------------------------------- sponsors
from ona_pipeline import sponsors as spon  # noqa: E402


@app.route("/sponsors")
def sponsors_index():
    recs = spon.records_with_status()
    from datetime import date as _d
    today = _d.today()
    for r in recs:
        r["in_date"] = spon.active(r, today)
    counts = Counter(r["review_status"] for r in recs)
    return render_template("sponsors.html", recs=recs, counts=counts, kinds=spon.KINDS, dir=spon.DIR,
                           public=json.load(open(os.path.join(spon.DIR, "sponsors_public.json"))).get("count", 0) if os.path.exists(os.path.join(spon.DIR, "sponsors_public.json")) else 0,
                           msg=request.args.get("msg"))


@app.post("/sponsors/decide")
def sponsors_decide():
    ids = request.form.getlist("id")
    status = request.form.get("status")
    if status not in ("pending", "approved", "rejected") or len(ids) != 1:
        abort(400)
    rec = next((r for r in spon.load_records() if r["id"] == ids[0]), None)
    if not rec:
        abort(404)
    if status == "approved" and spon.check(rec):
        return redirect(url_for("sponsors_index", msg="Cannot approve: " + "; ".join(spon.check(rec))))
    note = record("sponsor", ids, status, request.form.get("note") or None)
    spon.set_status(ids, status, note=note)
    return redirect(url_for("sponsors_index", msg=f"{ids[0]} is now {status}"))


@app.post("/sponsors/add")
def sponsors_add():
    f = request.form
    rec = {"id": re.sub(r"[^a-z0-9-]", "", f.get("id", "").lower())[:40], "name": f.get("name", "").strip(), "kind": f.get("kind"),
           "category": f.get("category", "").strip(), "description": f.get("description", "").strip(), "link": f.get("link", "").strip(),
           "start": f.get("start"), "end": f.get("end"), "placements": [p.strip() for p in f.get("placements", "").split(",") if p.strip()],
           "towns": [t.strip() for t in f.get("towns", "").split(",") if t.strip()]}
    recs = spon.load_records()
    if not rec["id"] or any(r["id"] == rec["id"] for r in recs):
        return redirect(url_for("sponsors_index", msg="Pick a new, unique id"))
    os.makedirs(spon.DIR, exist_ok=True)
    with open(os.path.join(spon.DIR, "sponsors.json"), "w") as fh:
        json.dump({"records": recs + [rec]}, fh, indent=1)
    probs = spon.check(rec)
    return redirect(url_for("sponsors_index", msg=f"Added {rec['id']} as pending" + (". It cannot be approved: " + "; ".join(probs) if probs else "")))


def _public_count():
    with open(os.path.join(review.DATA, "events_public.json")) as fh:
        return json.load(fh).get("count", 0)


if __name__ == "__main__":
    host = os.environ.get("REVIEW_HOST", "127.0.0.1")
    if host not in ("127.0.0.1", "localhost") and auth.mode() != "supabase":
        sys.exit("Refusing to listen on a public address without Supabase login configured.")
    print("review login mode:", auth.mode())
    app.run(host=host, port=int(os.environ.get("PORT", 5055)), debug=False)
