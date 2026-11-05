"""Event newsletters received at the project inbox (pivottrue@mail.grokbot.com).

The pipeline never logs in to a mailbox. A separate inbound step drops each message
into a folder (default newsletters/inbox/, or ONA_INBOX_DIR) as either:
  * <anything>.eml   raw RFC 822 message (IMAP export, Cloudflare Email Worker, forwarding), or
  * <anything>.json  {"message_id", "from", "to", "subject", "date", "html", "text",
                      "attachments": [{"filename", "content_type", "data_b64"}]}
                     (what an agent export from the Grok Bot inbox tools writes).
See NEWSLETTER-SOURCES.md, "Getting mail to the pipeline".

Extraction, deterministic only, in this order per message:
  1. .ics / text/calendar attachments (icalendar)
  2. schema.org Event JSON-LD inside the HTML body
  3. line patterns: a date header followed by items, or "date - title" lines
     (Patch AM "Title -> Venue, address 7:00 pm", Sanpete Happenings, Virgin Valley Voice...)
An item is kept only when it has a clear calendar date (month and day, or a full numeric
date). A year missing from the text is taken as the next occurrence after the email was
sent (never more than 300 days ahead). No date, no event.

Every event keeps the email subject, sender, date and message id in ev["newsletter"],
and links to the event page found in the email, else the newsletter's web version, else
the sender's listing page from SENDERS (url_kind "listing"). Tracking redirect links
(Mailchimp /track/click, Constant Contact rs6.net, HubSpot, Patch click links...) and
per-recipient parameters are never published.

Events are new rows in the review queue, so they are always PENDING; review.py also
refuses bulk "approve-source" for this source.

LLM step (not enabled): see llm_extract() below. It would run only for messages where the
deterministic passes found nothing, and anything it returns must pass the same checks
(date text present verbatim in the email, a real link, a known town) before it is queued.
"""
import base64
import email
import email.policy
import glob
import html as htmlmod
import json
import os
import re
from datetime import date, datetime, timedelta
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from zoneinfo import ZoneInfo

from .. import geo, schema, util

TZ = ZoneInfo("America/Denver")
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DIR = os.path.join(HERE, "newsletters", "inbox")

# sender (address or domain, lower case) -> label, default town, listing page.
# Filled in as signups are confirmed (NEWSLETTER-SOURCES.md). Unknown senders are still
# parsed; their items need a town from the text or they are dropped by the area filter.
SENDERS_FILE = os.path.join(HERE, "newsletters", "senders.json")

TRACKING_HOST = re.compile(r"(list-manage\.com|rs6\.net|ctctcdn|hubspotlinks|hs-sites|sendgrid\.net|"
                           r"mailchimpapp|mcusercontent|click\.|links\.|email\.|e\.patch\.com|t\.co$|bit\.ly|"
                           r"ow\.ly|mandrillapp|mailgun|sparkpost|awstrack|safelinks)", re.I)
SKIP_LINK = re.compile(r"unsubscribe|manage.?preferences|update.?profile|forward|facebook\.com|instagram\.com|"
                       r"twitter\.com|x\.com/|youtube\.com|linkedin\.com|tiktok\.com|mailto:|tel:|"
                       r"privacy|/subscribe|/join\b|apple\.com/app|play\.google\.com", re.I)
WEB_VERSION = re.compile(r"view (this )?(email )?(in|as a?) ?(your )?(browser|web ?page)|view online|web version", re.I)
DROP_PARAMS = re.compile(r"^(utm_|mc_|_hs|e$|ct$|hsCtaTracking|fbclid|gclid|ss_)", re.I)
FOOTER = re.compile(r"unsubscribe|you are receiving|you received this|copyright|©|all rights reserved|"
                    r"update your preferences|our mailing address|no longer wish", re.I)

MONTHS = {m: i for i, ms in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                         ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                         ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                         ("dec", "december")], 1) for m in ms}
MON = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
WD = r"(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?\.?,?\s+)?"
DASH = r"\s*(?:-|–|—|to|through|thru)\s*"
DATE_RE = re.compile(WD + MON + r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:" + DASH + r"(?:" + MON + r"\.?\s+)?(\d{1,2})(?:st|nd|rd|th)?)?"
                     r"(?:,?\s+(\d{4}))?\b", re.I)
NUM_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b")
TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s?m\.?(?:" + DASH + r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s?m\.?)?", re.I)
NOON_RE = re.compile(r"\bnoon\b", re.I)
SEP_RE = re.compile(r"\s+(?:—|–|→|->|\|)\s+|\s+-\s+|:\s+")
RECURRING = re.compile(r"\b(every|each|weekly|recurring|1st|2nd|3rd|4th|first|second|third|fourth|last)\s+"
                       r"(mon|tue|wed|thu|fri|sat|sun|week|month)", re.I)


# ---------------------------------------------------------------- message loading
class _Blocks(HTMLParser):
    """HTML -> list of (text, [hrefs]) blocks, one per paragraph-like element."""
    BLOCK = {"p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "br", "table", "section",
             "article", "header", "footer", "ul", "ol", "blockquote", "hr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.text, self.links, self.skip, self.anchor = [], [], [], 0, None
        self.anchors = []  # (anchor text, href)

    def _flush(self):
        t = re.sub(r"\s+", " ", "".join(self.text)).strip()
        if t:
            self.blocks.append((t, self.links))
        self.text, self.links = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "head", "title"):
            self.skip += 1
        if tag in self.BLOCK:
            self._flush()
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
                self.anchor = [href, []]

    def handle_endtag(self, tag):
        if tag in ("style", "script", "head", "title"):
            self.skip = max(0, self.skip - 1)
        if tag == "a" and self.anchor:
            self.anchors.append(("".join(self.anchor[1]).strip(), self.anchor[0]))
            self.anchor = None
        if tag in self.BLOCK:
            self._flush()

    def handle_data(self, d):
        if not self.skip:
            self.text.append(d)
            if self.anchor:
                self.anchor[1].append(d)


def _from_eml(raw):
    m = email.message_from_bytes(raw, policy=email.policy.default)
    html = text = None
    atts = []
    for part in m.walk():
        ct = part.get_content_type()
        fn = part.get_filename()
        if part.is_multipart():
            continue
        if fn or ct == "text/calendar":
            atts.append({"filename": fn or "invite.ics", "content_type": ct, "data": part.get_payload(decode=True) or b""})
        elif ct == "text/html" and html is None:
            html = part.get_content()
        elif ct == "text/plain" and text is None:
            text = part.get_content()
    return {"message_id": (m.get("Message-ID") or "").strip("<> "), "from": str(m.get("From") or ""),
            "subject": str(m.get("Subject") or ""), "date": str(m.get("Date") or ""),
            "html": html, "text": text, "attachments": atts,
            "list_id": str(m.get("List-Id") or "")}


def _from_json(d):
    atts = [{"filename": a.get("filename"), "content_type": a.get("content_type", ""),
             "data": base64.b64decode(a.get("data_b64") or "")} for a in d.get("attachments") or []]
    return {"message_id": d.get("message_id") or "", "from": d.get("from") or "", "subject": d.get("subject") or "",
            "date": d.get("date") or "", "html": d.get("html"), "text": d.get("text"), "attachments": atts,
            "list_id": d.get("list_id") or ""}


def load_messages(folder):
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.eml")) + glob.glob(os.path.join(folder, "*.json"))):
        if os.path.basename(p).startswith(("senders", "_")):
            continue
        try:
            if p.endswith(".eml"):
                msg = _from_eml(open(p, "rb").read())
            else:
                msg = _from_json(json.load(open(p)))
            msg["_path"] = os.path.basename(p)
            out.append(msg)
        except Exception as ex:  # noqa: BLE001
            out.append({"_path": os.path.basename(p), "_error": str(ex)})
    return out


# ---------------------------------------------------------------- links
def clean_link(u):
    """Return a publishable URL or None (tracking redirects, per-recipient links, social...)."""
    if not u:
        return None
    u = htmlmod.unescape(u.strip())
    if not u.startswith(("http://", "https://")) or SKIP_LINK.search(u) or util.is_redirect_wrapper(u):
        return None
    p = urlparse(u)
    if TRACKING_HOST.search(p.netloc) and "campaign-archive" not in p.netloc:
        return None
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not DROP_PARAMS.match(k)]
    return urlunparse(p._replace(query=urlencode(q), fragment=""))


def web_version(msg, anchors):
    for txt, href in anchors:
        if WEB_VERSION.search(txt or ""):
            c = clean_link(href)
            if c:
                return c
    for _, href in anchors:
        if re.search(r"campaign-archive\.com|mailchi\.mp/|myemail\.constantcontact\.com|patch\.com/.+/.+", href or ""):
            c = clean_link(href)
            if c:
                return c
    return None


# ---------------------------------------------------------------- dates
def _year_for(month, day, sent):
    """Next occurrence of month/day on or after (sent - 7 days), within 300 days, else None."""
    base = sent.date() - timedelta(days=7)
    for y in (base.year, base.year + 1):
        try:
            d = date(y, month, day)
        except ValueError:
            return None
        if d >= base:
            return d if (d - base).days <= 300 else None
    return None


def find_date(text, sent):
    """(start_date, end_date or None, matched text) for the first clear date in text, else None."""
    m = DATE_RE.search(text)
    if m:
        mon, d1, mon2, d2, yr = m.group(1), int(m.group(2)), m.group(3), m.group(4), m.group(5)
        month = MONTHS.get(mon.lower().rstrip("."))
        if month is None:
            month = MONTHS.get(mon.lower()[:3])
        if not month or not 1 <= d1 <= 31:
            return None
        if yr:
            try:
                start = date(int(yr), month, d1)
            except ValueError:
                return None
        else:
            start = _year_for(month, d1, sent)
            if not start:
                return None
        end = None
        if d2:
            m2 = MONTHS.get((mon2 or mon).lower()[:3]) if mon2 else month
            try:
                end = date(start.year + (1 if m2 < month else 0), m2, int(d2))
            except ValueError:
                end = None
            if end and (end < start or (end - start).days > 60):
                end = None
        return start, end, m.group(0)
    m = NUM_DATE_RE.search(text)
    if m:
        mo, d, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y = y + 2000 if y < 100 else y
        try:
            return date(y, mo, d), None, m.group(0)
        except ValueError:
            return None
    return None


def find_time(text):
    m = TIME_RE.search(text)
    if not m:
        return None, None
    def hm(h, mi, ap):
        h = int(h) % 12 + (12 if ap.lower() == "p" else 0)
        return h, int(mi or 0)
    s = hm(m.group(1), m.group(2), m.group(3))
    e = hm(m.group(4), m.group(5), m.group(6)) if m.group(4) else None
    return s, e


# ---------------------------------------------------------------- extraction passes
def from_ics(msg, data):
    from icalendar import Calendar
    out = []
    cal = Calendar.from_ical(data)
    for c in cal.walk("VEVENT"):
        st = c.get("DTSTART")
        if not st:
            continue
        s = st.dt
        e = c.get("DTEND").dt if c.get("DTEND") else None
        if isinstance(s, datetime) and s.tzinfo is None:
            s = s.replace(tzinfo=TZ)
        if isinstance(e, datetime) and e.tzinfo is None:
            e = e.replace(tzinfo=TZ)
        if isinstance(s, date) and not isinstance(s, datetime) and isinstance(e, date) and not isinstance(e, datetime):
            e = e - timedelta(days=1) if e > s else None
        out.append({"title": str(c.get("SUMMARY") or ""), "start": s, "end": e,
                    "all_day": not isinstance(s, datetime), "location": str(c.get("LOCATION") or ""),
                    "description": str(c.get("DESCRIPTION") or ""), "url": str(c.get("URL") or ""),
                    "uid": str(c.get("UID") or ""), "method": "ics attachment"})
    return out


def _jsonld_events(obj):
    if isinstance(obj, list):
        for x in obj:
            yield from _jsonld_events(x)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        types = t if isinstance(t, list) else [t]
        if any(isinstance(x, str) and x.endswith("Event") for x in types):
            yield obj
        for k in ("@graph", "itemListElement", "item", "subEvent"):
            if k in obj:
                yield from _jsonld_events(obj[k])


def _parse_iso(s):
    if not s:
        return None, False
    s = str(s)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return date.fromisoformat(s), True
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None, False
    return (d if d.tzinfo else d.replace(tzinfo=TZ)), False


def from_jsonld(msg, html):
    out = []
    for raw in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html or "", re.S | re.I):
        try:
            doc = json.loads(htmlmod.unescape(raw.strip()))
        except ValueError:
            continue
        for ev in _jsonld_events(doc):
            s, ad = _parse_iso(ev.get("startDate"))
            if not s:
                continue
            e, _ = _parse_iso(ev.get("endDate"))
            loc = ev.get("location") or {}
            if isinstance(loc, list):
                loc = loc[0] if loc else {}
            addr = loc.get("address") if isinstance(loc, dict) else ""
            if isinstance(addr, dict):
                addr = ", ".join(str(addr.get(k)) for k in ("streetAddress", "addressLocality", "addressRegion", "postalCode") if addr.get(k))
            out.append({"title": str(ev.get("name") or ""), "start": s, "end": e, "all_day": ad,
                        "location": ", ".join(x for x in [loc.get("name", "") if isinstance(loc, dict) else str(loc), addr or ""] if x),
                        "venue": loc.get("name", "") if isinstance(loc, dict) else "",
                        "description": str(ev.get("description") or ""), "url": str(ev.get("url") or ""),
                        "uid": str(ev.get("@id") or ev.get("url") or ""), "method": "json-ld"})
    return out


def _blocks(msg):
    if msg.get("html"):
        p = _Blocks()
        p.feed(msg["html"])
        p._flush()
        return p.blocks, p.anchors
    text = msg.get("text") or ""
    blocks = []
    for line in text.splitlines():
        line = line.strip(" \t•*·-")
        if line:
            links = re.findall(r"https?://[^\s<>()\"']+", line)
            line = re.sub(r"<?https?://[^\s<>()\"']+>?", "", line).strip()
            if line:
                blocks.append((line, links))
            elif links and blocks:
                blocks[-1][1].extend(links)
    return blocks, [("", u) for b in blocks for u in b[1]]


def _is_date_header(text, found):
    rest = text.replace(found[2], "", 1)
    return len(re.sub(r"[\W_]+", "", rest)) <= 3


def from_lines(msg, sent):
    """Date headers followed by items, or one-line 'date - title' items."""
    blocks, _ = _blocks(msg)
    out, current, header_age = [], None, 0
    for text, links in blocks:
        if FOOTER.search(text) and len(text) < 400:
            if re.search(r"unsubscribe|no longer wish|mailing address", text, re.I):
                break
            continue
        if len(text) > 600:
            continue
        found = find_date(text, sent)
        if found and _is_date_header(text, found):
            current, header_age = found, 0
            continue
        if RECURRING.search(text) and not found:
            continue
        if found:
            dt, line = found, text.replace(found[2], " ", 1)
        elif current and header_age < 12:
            dt, line = current, text
            header_age += 1
        else:
            continue
        line = re.sub(r"^\W+", "", line).strip()
        parts = SEP_RE.split(line, maxsplit=1)
        title = parts[0].strip(" ,.;:")
        rest = parts[1] if len(parts) > 1 else ""
        if not (4 <= len(title) <= 140) or not re.search(r"[A-Za-z]{3}", title):
            continue
        if not rest and not find_time(line)[0] and not (found and len(title) >= 8):
            continue  # a bare phrase under a header is too weak to call an event
        venue = ""
        mv = re.search(r"(?:→|->)\s*([^,]+)", line)
        if mv:
            venue = mv.group(1).strip()
        else:
            ma = re.search(r"\b(?:at|@)\s+(?:the\s+)?([A-Z][\w'’&.\- ]{2,60}?)(?:[,.;(]|\s+\d|\s+from|\s+on|$)", rest)
            if ma:
                venue = ma.group(1).strip()
        out.append({"title": title, "date": dt, "time": find_time(line), "location": line, "venue": venue,
                    "description": rest[:500], "links": links, "uid": f"{dt[0]}:{util.norm_title(title)}",
                    "method": "text pattern"})
    return out


def llm_extract(msg):  # pragma: no cover - documented hook, disabled
    """Plug-in point for an LLM extraction step (OFF unless ONA_LLM_EXTRACT=1 and a key is configured).

    Contract: given the message (subject, sender, text), return a list of dicts shaped like
    from_lines() output, each with a "date_text" that must appear verbatim in the email and an
    optional "link". fetch() re-validates every item with find_date() on date_text, keeps the
    same URL rules and the area filter still applies, so the model can add recall but never
    invent a date, a link or a town. Not implemented: no key is created in this job.
    """
    return []


# ---------------------------------------------------------------- main
def _senders():
    try:
        return json.load(open(os.environ.get("ONA_NEWSLETTER_SENDERS") or SENDERS_FILE))
    except (OSError, ValueError):
        return {}


def _sender_cfg(senders, addr):
    addr = addr.lower()
    dom = addr.split("@")[-1]
    for k in (addr, dom, ".".join(dom.split(".")[-2:])):
        if k in senders:
            return senders[k]
    return {}


def fetch(cfg, ctx):
    folder = os.environ.get("ONA_INBOX_DIR") or cfg.get("folder") or DEFAULT_DIR
    msgs = load_messages(folder) if os.path.isdir(folder) else []
    senders = _senders()
    fetched_at = util.iso(util.now_utc())
    events, problems = [], []
    for msg in msgs:
        if msg.get("_error"):
            problems.append(f"{msg['_path']}: unreadable ({msg['_error'][:80]})")
            continue
        name, addr = parseaddr(msg["from"])
        scfg = _sender_cfg(senders, addr)
        try:
            sent = parsedate_to_datetime(msg["date"]) if msg["date"] else None
        except (TypeError, ValueError):
            sent = None
        if sent is None:
            try:
                sent = datetime.fromisoformat(msg["date"].replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                problems.append(f"{msg['_path']}: no usable Date header, skipped")
                continue
        if sent.tzinfo is None:
            sent = sent.replace(tzinfo=TZ)
        _, anchors = _blocks(msg)
        web = web_version(msg, anchors)
        meta = {"subject": msg["subject"], "from": msg["from"], "sender_label": scfg.get("label") or name or addr,
                "date": sent.isoformat(), "message_id": msg["message_id"], "file": msg["_path"],
                "web_version": web}
        items = []
        for a in msg["attachments"]:
            if (a.get("content_type") == "text/calendar" or (a.get("filename") or "").lower().endswith(".ics")) and a["data"]:
                try:
                    items += from_ics(msg, a["data"])
                except Exception as ex:  # noqa: BLE001
                    problems.append(f"{msg['_path']}: bad ics ({ex})")
        items += from_jsonld(msg, msg.get("html"))
        if not items:
            items += from_lines(msg, sent)
        if not items:
            problems.append(f"{msg['_path']}: no dated items found ({msg['subject'][:60]})")
        for it in items:
            # town: the item text first; the sender's default town only when the text names no place
            town = geo.match_town(it.get("venue", ""), it.get("location", ""))
            # wall-clock times in a newsletter are local to the place (Mesquite is Pacific, Page is Arizona)
            ztown = town or scfg.get("default_town")
            TZL = ZoneInfo(geo.town_tz(ztown)) if ztown else TZ
            if it["method"] == "text pattern":
                d0, d1, _ = it["date"]
                (st, en) = it["time"]
                if st:
                    start = datetime(d0.year, d0.month, d0.day, *st, tzinfo=TZL)
                    end = datetime(d0.year, d0.month, d0.day, *en, tzinfo=TZL) if en else None
                    if end and end <= start:
                        end = None
                    all_day = False
                    if d1:
                        end = None  # multi-day with a daily time: keep the first day's start only
                else:
                    start, end, all_day = d0, d1, True
                link = next((c for c in (clean_link(u) for u in it["links"]) if c), None)
            else:
                start, end, all_day = it["start"], it["end"], it["all_day"]
                link = clean_link(it.get("url"))
            url, kind = link, "event_page"
            if not url:
                url, kind = (web, "listing") if web else (scfg.get("listing_url"), "listing")
            if not url:
                problems.append(f"{msg['_path']}: '{it['title'][:40]}' has no publishable link, skipped")
                continue
            ev, prob = schema.build(source=cfg["name"], source_event_id=f"{msg['message_id'] or msg['_path']}#{it['uid']}",
                                    title=it["title"], start=start, end=end, all_day=all_day,
                                    description=it.get("description", ""), venue=it.get("venue", ""),
                                    address=it.get("location", "")[:200], town=town, url=url, url_kind=kind,
                                    fetched_at=fetched_at, default_town=None if town else scfg.get("default_town"),
                                    source_categories=["newsletter"])
            if not ev:
                problems.append(f"{msg['_path']}: {prob}")
                continue
            ev["newsletter"] = dict(meta, method=it["method"])
            events.append(ev)
    return {"events": events, "problems": problems, "raw_count": len(msgs), "method": "newsletter inbox (deterministic)",
            "endpoint": folder}
