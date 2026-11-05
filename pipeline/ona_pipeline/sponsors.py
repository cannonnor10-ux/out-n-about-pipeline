"""Sponsor, featured and affiliate records. Reviewed like events; nothing shows until approved and in date.

Files (ONA_SPONSORS_DIR, default pipeline/data/sponsors):
  sponsors.json              {"records": [...]}  entered by Out N About, never scraped
  sponsor_review_state.json  {id: {"status", "note", "updated"}}
  sponsors_public.json       approved + allowed records only (dates are checked again at build time)

Record fields:
  id, name, kind (sponsored | featured | affiliate), category, description, link,
  start, end (YYYY-MM-DD, inclusive), placements: list of
    "presented_by:home" | "presented_by:events" | "presented_by:hikes"   "Presented by" strip
    "event_pin:<event id>"                                               featured event pin
    "plan_trip"                                                          hike page "Plan your trip" box
  towns (optional list, limits plan_trip to hikes near those towns)

CLI: python -m ona_pipeline.sponsors list|check|approve ID|reject ID [note]|reset ID|stats
"""
import json
import os
import re
import sys
from datetime import date, datetime

DIR = os.environ.get("ONA_SPONSORS_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sponsors")
KINDS = {"sponsored": "Sponsored", "featured": "Featured", "affiliate": "We may earn a commission"}
PLACEMENTS = re.compile(r"^(presented_by:(home|events|hikes)|event_pin:[A-Za-z0-9_-]+|plan_trip)$")

# Never-accept list. A restaurant that serves alcohol is fine; a business whose service or brand IS alcohol,
# adult content, or drugs is not.
NEVER_CATEGORIES = {"adult", "adult entertainment", "bar", "nightclub", "night club", "lounge", "liquor store", "liquor",
                    "brewery", "taproom", "winery", "distillery", "saloon", "tavern", "pub", "cannabis", "dispensary",
                    "cbd", "vape", "smoke shop", "head shop", "hookah", "kratom", "drugs", "adult party"}
NEVER_WORDS = [r"\bxxx\b", r"\bstrip ?club", r"\bgentlemen'?s club", r"\bescort", r"\bonlyfans\b", r"\badult (?:party|parties|toys?|store|content|entertainment)\b",
               r"\bbooty ?call", r"\bcannabis\b", r"\bmarijuana\b", r"\bdispensar(?:y|ies)\b", r"\bthc\b", r"\bcbd\b", r"\bkratom\b",
               r"\bdelta[- ]?8\b", r"\bvape\b", r"\bsmoke shop\b", r"\bhead shop\b", r"\bpsilocybin\b", r"\bshrooms?\b",
               r"\bnightclub\b", r"\bliquor\b", r"\bbar crawl\b", r"\bpub crawl\b", r"\bbooze\b", r"\bbottomless\b",
               r"\bhappy hour\b", r"\b(?:brewery|taproom|winery|distillery|saloon|tavern)\b", r"\bcocktail lounge\b", r"\b\w+ bar\b(?! ?(?:and|&) ?grill)"]
SAFE_BAR = re.compile(r"\b(?:salad|snack|granola|juice|coffee|espresso|smoothie|taco|candy|oxygen|climbing|monkey|chocolate|protein|nail|brow|lash|tool|handle|side|crow|sand|grab|scroll|top|menu|title|status|search) bar\b", re.I)


def check(rec):
    """Return a list of reasons the record cannot run. Empty list means it may go to review."""
    why = []
    if rec.get("kind") not in KINDS:
        why.append("kind must be sponsored, featured or affiliate")
    for k in ("id", "name", "category", "link", "start", "end"):
        if not rec.get(k):
            why.append(f"missing {k}")
    try:
        if date.fromisoformat(rec["start"]) > date.fromisoformat(rec["end"]):
            why.append("start is after end")
    except (KeyError, TypeError, ValueError):
        why.append("start and end must be YYYY-MM-DD")
    if not str(rec.get("link", "")).startswith("https://"):
        why.append("link must be https")
    bad = [p for p in rec.get("placements") or [] if not PLACEMENTS.match(p)]
    if not rec.get("placements") or bad:
        why.append("placements missing or unknown: " + ", ".join(bad))
    cat = str(rec.get("category", "")).strip().lower()
    if cat in NEVER_CATEGORIES:
        why.append(f"never-accept category: {cat}")
    text = " ".join(str(rec.get(k, "")) for k in ("name", "category", "description", "link")).lower()
    text = SAFE_BAR.sub(" ", text)
    hits = sorted({m.group(0) for w in NEVER_WORDS for m in re.finditer(w, text)})
    if hits and cat not in NEVER_CATEGORIES:
        why.append("never-accept wording: " + ", ".join(hits))
    return why


def label(rec):
    return KINDS.get(rec.get("kind"), "Sponsored")


def active(rec, today):
    try:
        return date.fromisoformat(rec["start"]) <= today <= date.fromisoformat(rec["end"])
    except (KeyError, TypeError, ValueError):
        return False


def _p(name, d=None):
    return os.path.join(d or DIR, name)


def load_records(d=None):
    try:
        return json.load(open(_p("sponsors.json", d))).get("records", [])
    except FileNotFoundError:
        return []


def load_state(d=None):
    try:
        return json.load(open(_p("sponsor_review_state.json", d)))
    except FileNotFoundError:
        return {}


def records_with_status(d=None):
    st = load_state(d)
    out = []
    for r in load_records(d):
        s = st.get(r.get("id"), {})
        out.append(dict(r, review_status=s.get("status", "pending"), review_note=s.get("note"), problems=check(r)))
    return out


def write_public(d=None):
    recs = [{k: v for k, v in r.items() if k not in ("review_status", "review_note", "problems")}
            for r in records_with_status(d) if r["review_status"] == "approved" and not r["problems"]]
    os.makedirs(d or DIR, exist_ok=True)
    json.dump({"generated_at": datetime.now().astimezone().isoformat(timespec="seconds"), "count": len(recs), "records": recs},
              open(_p("sponsors_public.json", d), "w"), indent=1)
    return len(recs)


def set_status(ids, status, note=None, d=None):
    if status not in ("pending", "approved", "rejected"):
        raise ValueError(status)
    recs = {r["id"]: r for r in load_records(d)}
    st = load_state(d)
    done = 0
    for i in ids:
        if i not in recs:
            continue
        if status == "approved" and check(recs[i]):
            raise ValueError(f"{i} fails the sponsor check: {'; '.join(check(recs[i]))}")
        st[i] = {"status": status, "note": note, "updated": datetime.now().astimezone().isoformat(timespec="seconds")}
        done += 1
    os.makedirs(d or DIR, exist_ok=True)
    json.dump(st, open(_p("sponsor_review_state.json", d), "w"), indent=1)
    write_public(d)
    return done


def public_for_build(path, today):
    """What the site may show today. Re-checks status-independent rules so a bad file can never render."""
    try:
        recs = json.load(open(path)).get("records", [])
    except FileNotFoundError:
        return []
    return [r for r in recs if not check(r) and active(r, today)]


if __name__ == "__main__":
    a = sys.argv[1:] or ["stats"]
    if a[0] == "list":
        for r in records_with_status():
            print(r["id"], r["kind"], r["review_status"], r["start"], r["end"], "PROBLEMS: " + "; ".join(r["problems"]) if r["problems"] else "")
    elif a[0] == "check":
        bad = {r["id"]: r["problems"] for r in records_with_status() if r["problems"]}
        print(json.dumps(bad, indent=1) if bad else "all records pass")
    elif a[0] in ("approve", "reject", "reset"):
        print(set_status([a[1]], {"approve": "approved", "reject": "rejected", "reset": "pending"}[a[0]], " ".join(a[2:]) or None))
    else:
        from collections import Counter
        print(dict(Counter(r["review_status"] for r in records_with_status())), "public:", write_public())
