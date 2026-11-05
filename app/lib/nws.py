"""Free NWS API (api.weather.gov, no key) with a small on-disk cache.

NWS asks every client to send a User-Agent that identifies the app and a contact.
Set ONA_NWS_CONTACT (an email or URL) before production; it is left generic here
so no personal address is sent from the prototype.
"""
import json
import os
import time
from datetime import datetime, timezone

import requests

CONTACT = os.environ.get("ONA_NWS_CONTACT", "Out N About Southern Utah, https://out-n-about-southern-utah.vercel.app")
UA = f"OutNAboutSouthernUtah/0.2 ({CONTACT})"
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache", "nws.json")
MAX_AGE = 3 * 3600
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept": "application/geo+json"})


def _load():
    try:
        return json.load(open(CACHE))
    except Exception:  # noqa: BLE001
        return {}


def _get(url):
    for i in range(3):
        try:
            r = S.get(url, timeout=20)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (404, 400):
                return None
        except requests.RequestException:
            pass
        time.sleep(1.5 * (i + 1))
    return None


def point(lat, lon, cache, now):
    key = f"{lat:.4f},{lon:.4f}"
    c = cache.get(key)
    if c and now - c.get("ts", 0) < MAX_AGE:
        return c
    out = {"ts": now, "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ok": False}
    p = _get(f"https://api.weather.gov/points/{key}")
    if p:
        pr = p["properties"]
        out["forecast_url"] = pr.get("forecast")
        out["office"] = pr.get("cwa")
        f = _get(pr["forecast"]) if pr.get("forecast") else None
        if f:
            out["periods"] = [{k: per.get(k) for k in ("name", "temperature", "temperatureUnit", "shortForecast",
                                                         "isDaytime", "windSpeed", "startTime")}
                              for per in f["properties"]["periods"][:4]]
            out["ok"] = True
    a = _get(f"https://api.weather.gov/alerts/active?point={key}")
    if a is not None:
        out["alerts"] = [{k: ft["properties"].get(k) for k in ("event", "headline", "severity", "ends", "expires", "areaDesc", "senderName")}
                         for ft in a.get("features", [])]
        out["alerts_ok"] = True
    if not out["ok"] and c:  # keep the last good copy when NWS is down
        c["stale"] = True
        return c
    cache[key] = out
    return out


def many(points):
    cache, now = _load(), time.time()
    res = {}
    for lat, lon in points:
        res[f"{lat:.4f},{lon:.4f}"] = point(lat, lon, cache, now)
        time.sleep(0.15)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(cache, open(CACHE, "w"))
    return res
