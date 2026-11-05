"""Run: cd pipeline && .venv/bin/python -m tests.test_newsletter_inbox   (uses TEST FIXTURES only)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures", "newsletters")
os.environ["ONA_INBOX_DIR"] = FIX
os.environ["ONA_NEWSLETTER_SENDERS"] = os.path.join(FIX, "senders.json")
sys.path.insert(0, os.path.dirname(HERE))

from ona_pipeline.adapters import newsletter_inbox as nl  # noqa: E402

res = nl.fetch({"name": "newsletters"}, {"log": print})
by = {e["title"]: e for e in res["events"]}
for e in res["events"]:
    print(f"{e['start']:<26} {e['town'] or '-':<16} {e['title']:<22} {e['url_kind']:<10} {e['url']}  [{e['newsletter']['method']}]")
print("problems:", *res["problems"], sep="\n  ")
fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


check("5 messages read", res["raw_count"] == 5)
check("every title is a TEST fixture", all(t.startswith("TEST") for t in by))
check("tree lighting: clean event link, utm/mc params stripped",
      by.get("TEST Tree Lighting", {}).get("url") == "https://example.org/events/test-tree-lighting")
check("tree lighting: 6 PM Mountain on Nov 14 2026", by.get("TEST Tree Lighting", {}).get("start", "").startswith("2026-11-14T18:00-07:00"))
check("tree lighting town Washington City", by.get("TEST Tree Lighting", {}).get("town") == "Washington City")
cf = by.get("TEST Craft Fair", {})
check("craft fair: tracking link not used, falls back to web version without e=",
      cf.get("url_kind") == "listing" and "list-manage" not in cf.get("url", "") and "e=" not in cf.get("url", ""))
check("craft fair: 10:00 to 14:00", cf.get("start", "").startswith("2026-11-14T10:00") and (cf.get("end") or "").startswith("2026-11-14T14:00"))
check("holiday concert from 'Dec. 5' header, 7 PM", by.get("TEST Holiday Concert", {}).get("start", "").startswith("2026-12-05T19:00"))
check("no recurring / undated / after-footer items", not any(k in by for k in ("TEST should not parse", "TEST Food Drive coming soon, date to be announced")) and not any("story time" in t for t in by))
check("patch quilt show Kanab 9 AM Nov 17", by.get("TEST Quilt Show", {}).get("start", "").startswith("2026-11-17T09:00-07:00") and by["TEST Quilt Show"]["town"] == "Kanab")
check("patch bingo: Mesquite in Pacific time, own link", by.get("TEST Bingo Night", {}).get("start", "").startswith("2026-11-17T18:30-08:00")
      and by["TEST Bingo Night"]["url"] == "https://example.com/kanab/test-bingo")
check("patch lantern walk: Page in Arizona time", by.get("TEST Lantern Walk", {}).get("start", "").startswith("2026-11-20T17:30-07:00") and by["TEST Lantern Walk"]["town"] == "Page")
check("patch mystery event without date skipped", "TEST Mystery Event" not in by)
check("ics attachment parsed (Pacific)", by.get("TEST Variety Show", {}).get("start", "").startswith("2026-11-21T19:00-08:00"))
check("json-ld parsed", by.get("TEST Holiday Play", {}).get("town") == "Cedar City" and by["TEST Holiday Play"]["url"] == "https://theater.example.org/test-holiday-play")
check("no-dates email yields nothing and is reported", any("05_no_dates" in p for p in res["problems"]))
check("newsletter metadata kept", all(e["newsletter"]["subject"] and e["newsletter"]["from"] and e["newsletter"]["message_id"] for e in res["events"]))
check("nothing pre-approved", all(e.get("review_status") in (None, "pending") for e in res["events"]))
print(f"\n{len(fails)} failed" if fails else "\nall checks passed")
sys.exit(1 if fails else 0)
