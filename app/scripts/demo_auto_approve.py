"""Auto-approve switch: ONA_AUTO_APPROVE=1 (alias ONA_DEMO_AUTO_APPROVE=1).

Runs on the demo copies in app/demo-data/ only (the real review state and Supabase are never written).
Every still-pending item that passes the holds below gets status "approved" with mode "auto",
so it is distinguishable from a person's decision. Carrol has NOT reviewed these. Any human decision
(approved or rejected, from the CLI, the review screen or Supabase) is left as it is and always wins.
Turn it off: build without ONA_AUTO_APPROVE (the normal demo selection is used again).
Writes app/demo-data/auto_approve_report.json with everything held back and why.
"""
import json
import os
import re
from collections import Counter

# ONA_AUTO_APPROVE=1 is the live setting (Carrol asked for permanent auto-approve, Nov 5, 2026).
# ONA_DEMO_AUTO_APPROVE=1 is kept as an alias so older scripts still work.
ON = os.environ.get("ONA_AUTO_APPROVE") == "1" or os.environ.get("ONA_DEMO_AUTO_APPROVE") == "1"
MODE = "auto"
AUTO_MODES = ("auto", "auto_demo")  # "auto_demo" = records written before the live switch
NOTE = "Added automatically (ONA_AUTO_APPROVE). Not reviewed by a person; a human decision always wins."
REPORT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "demo-data", "auto_approve_report.json")

# not family friendly as the service or brand; "wine pairing dinner" at a restaurant is still matched, so held for a person
ADULT = re.compile(r"\b(bar crawl|pub crawl|brewery|brewer(y|ies)|brewpub|taproom|tap room|distillery|winery|wine tasting|beer (fest|festival|garden|tasting)|"
                   r"cocktail|happy hour|saloon|tavern|nightclub|night club|21\s*\+|21 and over|adults? only|burlesque|strip(per)? club|"
                   r"drag (show|brunch)|lingerie|cannabis|marijuana|dispensary|cbd|kratom|vape|hookah|casino|gambling|poker|bingo night 21|"
                   r"xxx|erotic|sexy)\b", re.I)


def screen(text):
    m = ADULT.search(text or "")
    return m.group(0).lower() if m else None


def _report(kind, held, approved, kept_human):
    rep = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
    rep[kind] = {"auto_approved": approved, "human_decisions_kept": kept_human,
                 "held_back": dict(Counter(r for _, _, r in held)), "held_items": [{"id": i, "name": n, "reason": r} for i, n, r in held]}
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    json.dump(rep, open(REPORT, "w"), indent=1)


def events(state, evs):
    held, n, human = [], 0, 0
    seen = {}
    for e in evs:
        rec = state.get(e["id"])
        if rec is None:
            continue
        if rec["status"] != "pending" and rec.get("mode") not in AUTO_MODES:
            human += 1
            continue
        reason = None
        if e.get("hidden_by_default"):
            reason = "hidden by default (" + (e.get("civic_reason") or "civic or out of scope") + ")"
        elif e.get("location_flags") and not (e.get("location_quality") == "exact" and str(e.get("location_source", "")).startswith("venue gazetteer")):
            # flagged and not fixed by a hand-checked venue
            reason = "location flagged for review: " + "; ".join(e["location_flags"])[:120]
        else:
            w = screen(" ".join([e["title"], e.get("description") or "", e.get("venue") or "", " ".join(e.get("source_categories") or [])]))
            if w:
                reason = f"content check: '{w}' (held for a person to decide)"
        key = (e["title"].strip().lower(), e["start"][:16], (e.get("town") or "").lower())
        if not reason and key in seen:
            reason = f"duplicate of {seen[key]}"
        if reason:
            held.append((e["id"], e["title"], reason))
            if rec.get("mode") in AUTO_MODES:
                rec.update(status="pending"); rec.pop("mode", None); rec.pop("note", None)
            continue
        seen[key] = e["id"]
        rec.update(status="approved", mode=MODE, note=NOTE)
        n += 1
    _report("events", held, n, human)
    return n, held


def hikes(state, hk):
    held, n, human = [], 0, 0
    for h in hk:
        rec = state.get(h["id"])
        if rec is None:
            continue
        if rec["status"] != "pending" and rec.get("mode") not in AUTO_MODES:
            human += 1
            continue
        reason = None
        if h["hidden_by_default"]:
            r0 = (h.get("hidden_reasons") or ["hidden"])[0]
            reason = "hidden by quality rules: " + ("duplicate" if "duplicate" in r0 else re.sub(r"\s*\(.*", "", r0))
        elif screen(" ".join([h["name"]] + list(h.get("names") or []))):
            reason = "content check on name"
        if reason:
            held.append((h["id"], h["name"], reason))
            continue
        rec.update(status="approved", mode=MODE, note=NOTE)
        n += 1
    _report("hikes", held, n, human)
    return n, held
