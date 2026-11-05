"""Shared helpers: HTTP, text cleanup, time zones, ids, categories, civic tags."""
import hashlib
import html
import re
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/130.0 Safari/537.36 OutNAboutEventsBot/0.2 (+https://out-n-about-southern-utah.vercel.app)")
BOT_TOKEN = "OutNAboutEventsBot"
DEFAULT_DELAY = 1.0          # seconds between requests to the same host
_last_hit, _delays, _robots = {}, {}, {}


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
        s.headers.update({"User-Agent": UA, "Accept": "*/*"})
        _session = s
    return _session


def get(url, timeout=30, retries=2, **kw):
    """GET with small retry and backoff. Raises on final failure."""
    last = None
    for i in range(retries + 1):
        try:
            _polite(url)
            r = session().get(url, timeout=timeout, **kw)
            if r.status_code >= 500 or r.status_code == 429:
                raise requests.HTTPError(f"HTTP {r.status_code} for {url}")
            r.raise_for_status()
            if not r.content:
                raise requests.HTTPError(f"empty body for {url}")
            return r
        except RobotsDisallowed:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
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
