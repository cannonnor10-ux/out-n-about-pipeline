"""Shared helpers: HTTP, text cleanup, time zones, ids, categories, civic tags."""
import atexit
import hashlib
import html
import json
import os
import re
import time
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import requests

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/130.0 Safari/537.36 OutNAboutEventsBot/0.2 (+https://out-n-about-southern-utah.vercel.app)")
BOT_TOKEN = "OutNAboutEventsBot"
DEFAULT_DELAY = 1.0          # seconds between requests to the same host
_last_hit, _delays, _robots = {}, {}, {}
_browser_pref_hosts, _browser_skip_hosts = set(), set()
_pw = _browser = _browser_ctx = None


class RobotsDisallowed(Exception):
    pass


def set_delay(host, seconds):
    """Per-host politeness delay (sources set this from the site's robots Crawl-delay)."""
    _delays[host] = max(_delays.get(host, 0), float(seconds))


def _robots_for(scheme, host):
    key = f"{scheme}://{host}"
    if key not in _robots:
        from urllib import robotparser
        rp = robotparser.RobotFileParser()
        try:
            r = session().get(key + "/robots.txt", timeout=15)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:  # noqa: BLE001
            rp.parse([])
        _robots[key] = rp
        cd = rp.crawl_delay(BOT_TOKEN) or rp.crawl_delay("*")
        if cd:
            set_delay(host, cd)
    return _robots[key]


def _polite(url):
    from urllib.parse import urlsplit
    u = urlsplit(url)
    rp = _robots_for(u.scheme, u.netloc)
    if not (rp.can_fetch(BOT_TOKEN, url) and rp.can_fetch("*", url)):
        raise RobotsDisallowed(f"robots.txt disallows {url}")
    wait = _delays.get(u.netloc, DEFAULT_DELAY) - (time.time() - _last_hit.get(u.netloc, 0))
    if wait > 0:
        time.sleep(wait)
    _last_hit[u.netloc] = time.time()

_session = None


def session():
    global _session
    if _session is None:
        s = requests.Session()
        s.headers.update({
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,text/calendar;q=0.8,*/*;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
        })
        _session = s
    return _session


class Fetched:
    """Minimal response stand-in for a Playwright fallback fetch."""

    def __init__(self, url, status_code, content, headers=None):
        self.url = url
        self.status_code = status_code
        self.content = content or b""
        self.headers = headers or {}
        self.encoding = "utf-8"

    @property
    def text(self):
        return self.content.decode(self.encoding, "replace")

    def json(self):
        return json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code} for {self.url}")


def _challenge(resp):
    """True when a WAF or bot wall answered instead of the feed."""
    if resp is None:
        return False
    if resp.status_code in (403, 429):
        return True
    body = (resp.content or b"")[:800].lower()
    return b"just a moment" in body or b"cf-browser-verification" in body or b"too many requests" in body


def _retry_wait(resp, attempt):
    if resp is not None:
        raw = (resp.headers or {}).get("Retry-After")
        if raw:
            try:
                return min(60.0, max(1.0, float(raw)))
            except ValueError:
                pass
        if resp.status_code == 429:
            return min(60.0, 12.0 * (attempt + 1))
    return 1.5 * (attempt + 1)


def _close_browser():
    global _pw, _browser, _browser_ctx
    for obj in (_browser_ctx, _browser):
        try:
            if obj is not None:
                obj.close()
        except Exception:  # noqa: BLE001
            pass
    try:
        if _pw is not None:
            _pw.stop()
    except Exception:  # noqa: BLE001
        pass
    _pw = _browser = _browser_ctx = None


atexit.register(_close_browser)


def _ensure_browser():
    """Launch Chromium once per process. Returns False when Playwright is unavailable."""
    global _pw, _browser, _browser_ctx
    if _browser_ctx is not None:
        return True
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    try:
        _pw = sync_playwright().start()
        launch = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        chrome = "/usr/bin/google-chrome"
        if os.path.exists(chrome):
            launch["executable_path"] = chrome
        _browser = _pw.chromium.launch(**launch)
        # Use Chromium's own UA. Some nginx rules 403 the bot token even in a real browser.
        _browser_ctx = _browser.new_context(locale="en-US", accept_downloads=True)
        return True
    except Exception:  # noqa: BLE001
        _close_browser()
        return False


def browser_get(url, timeout=45):
    """Fetch url in Chromium. Used when plain HTTP is blocked (403/challenge) from datacenter IPs."""
    if not _ensure_browser():
        raise RuntimeError("playwright browser unavailable")
    page = _browser_ctx.new_page()
    try:
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=int(timeout * 1000))
        except Exception as e:  # noqa: BLE001
            if "Download is starting" not in str(e):
                raise
            api = _browser_ctx.request.get(url, timeout=int(timeout * 1000))
            body = api.body()
            out = Fetched(url, api.status, body, dict(api.headers))
            if _challenge(out) or out.status_code >= 400 or not out.content:
                raise requests.HTTPError(f"HTTP {out.status_code} for {url}")
            return out
        for _ in range(12):
            title = ""
            try:
                title = page.title() or ""
            except Exception:  # noqa: BLE001
                pass
            if "just a moment" not in title.lower():
                break
            page.wait_for_timeout(1000)
        status = resp.status if resp is not None else 0
        body = resp.body() if resp is not None else b""
        headers = dict(resp.headers) if resp is not None else {}
        final = page.url or url
        # JSON endpoints sometimes render inside <pre>; prefer the raw navigation body.
        if (not body or body.lstrip()[:1] == b"<") and "application/json" in (headers.get("content-type") or ""):
            body = (page.inner_text("body") or "").encode()
        out = Fetched(final, status, body, headers)
        if _challenge(out) or out.status_code >= 400 or not out.content:
            raise requests.HTTPError(f"HTTP {out.status_code} for {url}")
        return out
    finally:
        page.close()


def get(url, timeout=30, retries=4, **kw):
    """GET with retry, backoff, and a Chromium fallback for bot walls. Raises on final failure."""
    last = None
    last_resp = None
    host = urlsplit(url).netloc
    if host in _browser_pref_hosts and host not in _browser_skip_hosts:
        try:
            _polite(url)
            return browser_get(url, timeout=max(timeout, 45))
        except RobotsDisallowed:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            _browser_pref_hosts.discard(host)
    for i in range(retries + 1):
        try:
            _polite(url)
            r = session().get(url, timeout=timeout, **kw)
            last_resp = r
            if r.status_code >= 500 or r.status_code == 429 or _challenge(r):
                raise requests.HTTPError(f"HTTP {r.status_code} for {url}")
            r.raise_for_status()
            if not r.content:
                raise requests.HTTPError(f"empty body for {url}")
            return r
        except RobotsDisallowed:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            # Persistent bot walls will not clear with more plain HTTP retries; fall through to Chromium.
            if last_resp is not None and last_resp.status_code == 403:
                break
            # 429: keep retrying plain HTTP with a longer pause; Chromium is a poor fit for iCal downloads.
            time.sleep(_retry_wait(last_resp, i))
    # Browser fallback is for bot walls (403 / challenge pages), not for 429 rate limits.
    rate_limited = last_resp is not None and last_resp.status_code == 429
    if host not in _browser_skip_hosts and not rate_limited:
        try:
            _polite(url)
            out = browser_get(url, timeout=max(timeout, 45))
            _browser_pref_hosts.add(host)
            return out
        except RobotsDisallowed:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            _browser_skip_hosts.add(host)
    raise last


def clean_text(s, limit=None):
    if not s:
        return ""
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", str(s))
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(html.unescape(s))
    s = s.replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s*\n\s*", "\n", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0] + "..."
    return s


def now_utc():
    return datetime.now(ZoneInfo("UTC"))


def iso(dt):
    if dt is None:
        return None
    if isinstance(dt, datetime):
        return dt.isoformat(timespec="minutes") if dt.second == 0 else dt.isoformat(timespec="seconds")
    return dt.isoformat()


def to_display(dt, tz):
    """Convert an aware datetime to the display zone. Dates pass through."""
    if isinstance(dt, datetime):
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("America/Denver"))
        return dt.astimezone(ZoneInfo(tz))
    return dt


def end_instant(start, end, all_day):
    """An aware UTC instant used to decide whether an event is in the past."""
    ref = end or start
    if isinstance(ref, datetime):
        return ref
    if isinstance(ref, date):
        # all-day: treat as over at the end of that local day (Denver is close enough
        # for filtering; display zone handled elsewhere)
        d = ref if end is None or not all_day else ref
        return datetime(d.year, d.month, d.day, 23, 59, tzinfo=ZoneInfo("America/Denver"))
    return None


def make_id(source, key):
    h = hashlib.sha1(f"{source}|{key}".encode()).hexdigest()[:12]
    return f"{source}-{h}"


GOOGLE_REDIRECT = re.compile(r"^https?://(www\.)?google\.[a-z.]+/(url|search)\?", re.I)


def is_redirect_wrapper(url):
    if not url:
        return True
    return bool(GOOGLE_REDIRECT.match(url)) or "vertexaisearch" in url or "l.facebook.com" in url


CIVIC_WORDS = re.compile(
    r"\b(city council|town council|council meeting|planning commission|planning and zoning|"
    r"commission meeting|board meeting|board of adjustment|public hearing|work session|"
    r"workshop meeting|meeting agenda|redevelopment agency|\bRDA\b|special meeting|"
    r"budget hearing|appeal authority|historic preservation commission|"
    r"advisory board|advisory committee|offices? closed|city offices closed|town offices closed|"
    r"closed for|holiday closure|board of directors|canvass)\b", re.I)
CIVIC_CATEGORIES = re.compile(r"meeting|administration|building|zoning|engineering|public works|"
                              r"community development|economic development|airport", re.I)
EVENTISH = re.compile(r"concert|festival|show\b|market|parade|lighting|fair\b|celebration|performance|"
                      r"tour\b|night|party|tribute|recital|dance", re.I)
HOLIDAYS = re.compile(r"^(new year'?s( day| eve)?|martin luther king( jr\.?)?( day)?|mlk day|presidents'? day|"
                      r"memorial day|independence day|juneteenth|pioneer day|labor day|columbus day|"
                      r"indigenous peoples'? day|veteran'?s'? day|thanksgiving( day)?|day after thanksgiving|"
                      r"christmas( day| eve)?)( holiday)?( observed)?( \(observed\))?( - (city|town) offices closed)?$", re.I)


CIVIC_SOURCE_WORDS = re.compile(r"\b(board|meeting|committee|commission|council|hearing|session)\b", re.I)


def civic_reason(title, source_categories=(), civic_source=False):
    t = title or ""
    if HOLIDAYS.search(t.strip()) or re.match(r"^\W*closed\b", t.strip(), re.I):
        return "holiday or office closure"
    if CIVIC_WORDS.search(t):
        return "government meeting"
    cats = [c for c in (source_categories or ()) if c]
    if cats and all(CIVIC_CATEGORIES.search(c) for c in cats) and not EVENTISH.search(t):
        return f"civic calendar category: {', '.join(cats)}"
    if civic_source and CIVIC_SOURCE_WORDS.search(t) and not EVENTISH.search(t):
        return "government board or meeting (city calendar)"
    return None


CATEGORY_RULES = [
    ("music", r"\b(concert|music|musical evening|bands?|symphony|orchestra|choir|jazz|bluegrass|tribute|dj|singers?|opera|acoustic)\b"),
    ("theater-arts", r"\b(theat(er|re)|musical|broadway|ballet|dance|art|arts|artists?|gallery|exhibit(ion)?|museum|film|cinema|comedy|improv|poetry|painting|sketching|watercolor)\b"),
    ("festival", r"\b(festival|fair|fest|parade|celebration|carnival|rodeo|regatta|balloons?)\b"),
    ("market", r"\b(market|bazaar|craft fair|swap meet|farmers)\b"),
    ("outdoors", r"\b(hikes?|hiking|trails?|ranger|star ?party|stargaze|astronomy|night sky|bike|cycling|kayak|paddle|fishing|birds?|birding|wildlife|campfire|climb(ing)?|nature|weed pulling|service project)\b"),
    ("sports", r"\b(race|marathon|5k|10k|triathlon|tournament|football|basketball|soccer|volleyball|baseball|softball|golf|ironman|athletics|pickleball|yoga|fitness|exercise)\b"),
    ("family-kids", r"\b(kids|children|family|storytime|story time|youth|teens?|junior ranger)\b"),
    ("food-drink", r"\b(food|dinner|brunch|wine|beer|tasting|cooking|cookbook|chef|bbq|barbecue|chili)\b"),
    ("learning", r"\b(class|workshop|lecture|talk|speaker|seminar|presentation|course|training|lesson|club)\b"),
    ("holiday", r"\b(christmas|halloween|thanksgiving|holiday|new year'?s?|easter|trunk or treat|lights|light parade|wreaths)\b"),
]


def categorize(title, desc="", source_categories=()):
    blob = " ".join([title or "", " ".join(source_categories or ()), (desc or "")[:200]]).lower()
    for name, pat in CATEGORY_RULES:
        if re.search(pat, blob):
            return name
    return "community"


def norm_title(t):
    t = (t or "").lower()
    t = re.sub(r"&amp;|&", " and ", t)
    t = re.sub(r"\b(19|20)\d{2}\b", " ", t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = re.sub(r"\b(the|a|an|at|in|of|and|with|presents|live)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()
