"""Check that every event URL resolves. HEAD first, GET if HEAD is refused.

Polite: URLs are grouped by host. Hosts run in parallel, but each host is
checked one URL at a time with that host's delay (robots.txt Crawl-delay, else
1 s), and robots.txt is respected. Hosts with a long Crawl-delay get a time
budget per run; URLs not reached keep their last result (or stay unchecked).
"""
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from urllib.parse import urlparse

import requests

from . import util

HOST_BUDGET_S = 420          # max seconds spent per host per run
SLOW_HOST_DELAY = 5          # hosts at or above this delay reuse ok results for 7 days


def check(url, timeout=20, _retry=True):
    s = util.session()
    res = {"url": url, "status": None, "final_url": None, "ok": False, "error": None, "method": "HEAD"}
    try:
        util._polite(url)
        r = s.head(url, allow_redirects=True, timeout=timeout)
        if r.status_code in (403, 405, 400, 501) or r.status_code >= 500:
            res["method"] = "GET"
            util._polite(url)
            r = s.get(url, allow_redirects=True, timeout=timeout, stream=True)
            r.close()
        res["status"], res["final_url"] = r.status_code, r.url
        res["ok"] = r.status_code < 400
        if res["ok"] and urlparse(r.url).netloc != urlparse(url).netloc:
            res["note"] = "redirects off-site"
    except util.RobotsDisallowed as e:
        res["ok"], res["error"] = None, str(e)
    except requests.RequestException as e:
        if _retry and isinstance(e, (requests.Timeout, requests.ConnectionError)):
            time.sleep(3)
            return check(url, timeout=45, _retry=False)
        res["error"] = type(e).__name__ + ": " + str(e)[:160]
    res["checked_at"] = util.iso(util.now_utc())
    return res


def _host_worker(urls):
    out, t0 = [], time.time()
    for u in urls:
        if time.time() - t0 > HOST_BUDGET_S:
            break
        out.append(check(u))
    return out


def check_all(urls, workers=8, cache=None, max_age_hours=24):
    """Check unique URLs. Results that were ok within max_age_hours are reused from cache."""
    urls = sorted(set(u for u in urls if u))
    cache = cache or {}
    now = util.now_utc()
    out, by_host = {}, defaultdict(list)
    for u in urls:
        host = urlparse(u).netloc
        try:
            util._robots_for(urlparse(u).scheme, host)
        except Exception:  # noqa: BLE001
            pass
        slow = util._delays.get(host, util.DEFAULT_DELAY) >= SLOW_HOST_DELAY
        c = cache.get(u)
        if c and c.get("ok") and c.get("checked_at"):
            age = now - datetime.fromisoformat(c["checked_at"])
            if age < timedelta(hours=24 * 7 if slow else max_age_hours):
                out[u] = dict(c, cached=True)
                continue
        by_host[host].append(u)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for results in ex.map(_host_worker, by_host.values()):
            for r in results:
                out[r["url"]] = r
    # URLs a slow host did not reach this run: keep the previous result if any
    for u in urls:
        if u not in out and u in cache:
            out[u] = dict(cache[u], cached=True)
    return out
