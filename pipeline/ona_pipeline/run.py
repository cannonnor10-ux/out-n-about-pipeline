"""Run the whole pipeline: fetch -> normalize -> filter -> dedupe -> review state -> link check -> outputs.

  python -m ona_pipeline.run [--only greater-zion,tuacahn] [--no-linkcheck]
"""
import argparse
import json
import os
import time
import traceback
from collections import Counter
from datetime import date, datetime, timedelta

from . import geocode, dedupe, filters, linkcheck, review, util
from .sources import SOURCES

DATA = review.DATA


def _start_instant(ev):
    s = ev["_start_obj"]
    if isinstance(s, datetime):
        return s
    from zoneinfo import ZoneInfo
    return datetime(s.year, s.month, s.day, tzinfo=ZoneInfo(ev["timezone"]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--no-linkcheck", action="store_true")
    ap.add_argument("--fresh-links", action="store_true", help="ignore the 24h link-check cache")
    ap.add_argument("--offline-geocode", action="store_true", help="use only the geocode cache, no network")
    a = ap.parse_args(argv)
    os.makedirs(DATA, exist_ok=True)
    started = util.now_utc()
    logs = []

    def log(m):
        line = f"{datetime.now().astimezone():%Y-%m-%d %H:%M:%S %Z} {m}"
        print(line, flush=True)
        logs.append(line)

    only = set(a.only.split(",")) if a.only else None
    cfg_by = {c["name"]: c for c in SOURCES}
    all_events, per_source, failures, announcements = [], {}, [], []
    for cfg in SOURCES:
        if only and cfg["name"] not in only:
            continue
        t0 = time.time()
        try:
            res = cfg["adapter"].fetch(cfg, {"log": log})
            evs = res["events"]
            announcements += res.get("announcements", [])
            per_source[cfg["name"]] = {"label": cfg["label"], "endpoint": res.get("endpoint"), "method": res.get("method"),
                                       "raw_items": res["raw_count"], "normalized": len(evs),
                                       "problems": len(res["problems"]), "problem_samples": res["problems"][:5],
                                       "announcements": len(res.get("announcements", [])),
                                       "seconds": round(time.time() - t0, 1), "status": "ok"}
            if res.get("method", "").endswith("fallback"):
                failures.append({"source": cfg["name"], "error": res["problems"][0], "degraded": True})
            all_events += evs
            log(f"[{cfg['name']}] {res['raw_count']} raw, {len(evs)} normalized via {res.get('method')}")
        except Exception as ex:  # noqa: BLE001
            per_source[cfg["name"]] = {"label": cfg["label"], "status": "failed", "error": str(ex)[:300]}
            failures.append({"source": cfg["name"], "error": str(ex)[:300], "trace": traceback.format_exc()[-800:]})
            log(f"[{cfg['name']}] FAILED: {ex}")

    kept, dropped = filters.apply(all_events, cfg_by, now=started)
    for name in per_source:
        if per_source[name].get("status") == "ok":
            per_source[name]["after_filters"] = sum(1 for e in kept if e["source"] == name)
    geo_calls = geocode.locate_all(kept, offline=a.offline_geocode)
    log(f"locations: {dict(Counter(e['location_quality'] for e in kept))}, geocoder calls {geo_calls}")
    deduped, merges = dedupe.dedupe(kept)
    for name in per_source:
        if per_source[name].get("status") == "ok":
            per_source[name]["after_dedupe"] = sum(1 for e in deduped if e["source"] == name)
            per_source[name]["civic_hidden"] = sum(1 for e in deduped if e["source"] == name and e["is_civic"])

    st = review.load_state()
    new_ids = review.apply_state(deduped, st)
    review.save_state(st)

    # link check
    link = {}
    if not a.no_linkcheck:
        urls = [e["url"] for e in deduped]
        log(f"checking {len(set(urls))} unique event URLs")
        lc_path = os.path.join(DATA, "linkcheck.json")
        cache = json.load(open(lc_path)) if os.path.exists(lc_path) and not a.fresh_links else {}
        link = linkcheck.check_all(urls, cache=cache)
        log(f"link check: {sum(1 for r in link.values() if r.get('cached'))} reused from cache (<24h, ok)")
        with open(os.path.join(DATA, "linkcheck.json"), "w") as f:
            json.dump(link, f, indent=1)
    for e in deduped:
        r = link.get(e["url"])
        e["url_ok"] = None if r is None else r["ok"]
        e["url_status"] = None if r is None else (r["status"] or r["error"])

    now = started
    horizon = now + timedelta(days=14)
    upcoming14 = [e for e in deduped if _start_instant(e) <= horizon]
    for e in deduped:
        for k in ("_start_obj", "_end_obj", "_loc_text"):
            e.pop(k, None)

    # a source that failed this run (blocked, rate limited, down) keeps its last good upcoming events,
    # marked carried_over, so one bad fetch does not empty it from the site
    failed = {f["source"] for f in failures if not f.get("degraded")}
    prev_path = os.path.join(DATA, "events.json")
    if failed and os.path.exists(prev_path):
        have = {e["id"] for e in deduped}
        today = now.date().isoformat()
        carried = [e for e in json.load(open(prev_path))["events"]
                   if e["source"] in failed and e["id"] not in have and (e.get("end") or e["start"])[:10] >= today]
        for e in carried:
            e["carried_over"] = True
        review.apply_state(carried, st)
        review.save_state(st)
        deduped += carried
        for name in failed:
            per_source[name]["carried_over"] = sum(1 for e in carried if e["source"] == name)
        log(f"carried over {len(carried)} upcoming events from failed sources {sorted(failed)}")

    gen = util.iso(util.now_utc())
    with open(os.path.join(DATA, "events.json"), "w") as f:
        json.dump({"generated_at": gen, "count": len(deduped), "events": deduped}, f, indent=1)
    pub = [e for e in deduped if e["review_status"] == "approved" and not e["hidden_by_default"]]
    with open(os.path.join(DATA, "events_public.json"), "w") as f:
        json.dump({"generated_at": gen, "count": len(pub), "events": pub}, f, indent=1)
    with open(os.path.join(DATA, "announcements.json"), "w") as f:
        json.dump({"generated_at": gen, "items": announcements}, f, indent=1)

    broken = [r for r in link.values() if r["ok"] is False]
    report = {
        "generated_at": gen,
        "run_seconds": round((util.now_utc() - started).total_seconds(), 1),
        "totals": {"raw_normalized": len(all_events), "after_filters": len(kept), "after_dedupe": len(deduped),
                   "duplicates_merged": len(merges), "dropped": dropped,
                   "visible_by_default": sum(1 for e in deduped if not e["hidden_by_default"]),
                   "civic_hidden": sum(1 for e in deduped if e["hidden_by_default"]),
                   "new_pending_this_run": new_ids,
                   "review_status": dict(Counter(e["review_status"] for e in deduped)),
                   "approved_public": len(pub)},
        "per_source": per_source,
        "per_town": dict(Counter(e["town"] for e in deduped).most_common()),
        "per_town_visible": dict(Counter(e["town"] for e in deduped if not e["hidden_by_default"]).most_common()),
        "per_category": dict(Counter(e["category"] for e in deduped).most_common()),
        "upcoming_14_days": {"all": len(upcoming14), "visible": sum(1 for e in upcoming14 if not e["hidden_by_default"]),
                             "civic_hidden": sum(1 for e in upcoming14 if e["hidden_by_default"]),
                             "by_source": dict(Counter(e["source"] for e in upcoming14 if not e["hidden_by_default"]).most_common())},
        "links": {"checked": len(link), "ok": len(link) - len(broken), "broken": len(broken),
                  "broken_list": [{"url": r["url"], "status": r["status"], "error": r["error"]} for r in broken],
                  "listing_urls": sum(1 for e in deduped if e["url_kind"] == "listing"),
                  "redirect_wrappers_rejected": "Google or other redirect URLs are rejected at normalize time"},
        "failures": failures,
        "announcements": len(announcements),
    }
    report["locations"] = geocode.report(deduped, os.path.join(DATA, "locations_report.md"),
                                         os.path.join(DATA, "locations_report.json"), geo_calls)["counts"]
    with open(os.path.join(DATA, "report.json"), "w") as f:
        json.dump(report, f, indent=1)
    with open(os.path.join(DATA, "report.md"), "w") as f:
        f.write(render_md(report))
    with open(os.path.join(DATA, "run.log"), "a") as f:
        f.write("\n".join(logs) + "\n")
    log(f"done: {len(deduped)} events ({report['totals']['visible_by_default']} visible), "
        f"{len(upcoming14)} in next 14 days, {len(broken)} broken links, {len(failures)} failures")
    return report


def render_md(r):
    t = r["totals"]
    L = [f"# Out N About events pipeline report", "", f"Generated: {r['generated_at']} (run took {r['run_seconds']}s)", "",
         "## Totals", "",
         f"- Normalized from feeds: {t['raw_normalized']}",
         f"- After area and date filters: {t['after_filters']} (dropped: {t['dropped']})",
         f"- After dedupe: {t['after_dedupe']} ({t['duplicates_merged']} duplicates merged)",
         f"- Visible by default: {t['visible_by_default']}; civic meetings hidden: {t['civic_hidden']}",
         f"- Review status: {t['review_status']}; approved and public: {t['approved_public']}",
         f"- Upcoming in next 14 days: {r['upcoming_14_days']['all']} total, {r['upcoming_14_days']['visible']} visible, "
         f"{r['upcoming_14_days']['civic_hidden']} civic", "",
         "## Per source", "", "| Source | Method | Raw | Normalized | After filters | After dedupe | Civic | Problems | Status |",
         "|---|---|---|---|---|---|---|---|---|"]
    for n, s in r["per_source"].items():
        if s.get("status") != "ok":
            L.append(f"| {n} | - | - | - | - | - | - | - | FAILED: {s.get('error')}{f" (kept {s['carried_over']} earlier events)" if s.get('carried_over') else ''} |")
            continue
        L.append(f"| {n} | {s['method']} | {s['raw_items']} | {s['normalized']} | {s.get('after_filters')} | "
                 f"{s.get('after_dedupe')} | {s.get('civic_hidden')} | {s['problems']} | ok |")
    L += ["", "## Per town (all / visible)", ""]
    for town, n in r["per_town"].items():
        L.append(f"- {town}: {n} / {r['per_town_visible'].get(town, 0)}")
    L += ["", "## Categories", ""] + [f"- {k}: {v}" for k, v in r["per_category"].items()]
    lk = r["links"]
    L += ["", "## Links", "", f"- Checked {lk['checked']} unique URLs: {lk['ok']} ok, {lk['broken']} broken",
          f"- Events whose url is a listing page, not a per-event page: {lk['listing_urls']}"]
    for b in lk["broken_list"][:50]:
        L.append(f"  - {b['url']} ({b['status'] or b['error']})")
    L += ["", "## Failures", ""] + ([f"- {f['source']}: {f['error']}" for f in r["failures"]] or ["- none"])
    L += ["", f"## Announcements (news items needing a human): {r['announcements']}", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
