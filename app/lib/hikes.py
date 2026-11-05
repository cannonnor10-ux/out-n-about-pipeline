"""Hikes for the site: load approved hikes, render profile SVG, GPX, share image, nearby events.

Only approved, not-hidden hikes are built. Every number keeps its status: verified (official page),
sourced (named open dataset), estimated (we computed it), unverified (earlier list).
"""
import hashlib
import json
import math
import os
import re
from urllib.parse import quote_plus
from xml.sax.saxutils import escape as xesc

from .ui import esc

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(HERE, "cache", "hikeimg")
_FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")


def _font(path):  # box path first, then the copy in app/fonts (CI)
    alt = os.path.join(_FONTS, os.path.basename(path))
    return path if os.path.exists(path) or not os.path.exists(alt) else alt


F_SERIF = _font("/usr/share/fonts/truetype/sand-box/google/Fraunces/Fraunces-VariableFont_SOFT,WONK,opsz,wght.ttf")
F_SANS = _font("/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf")
TZ = {"UT": "America/Denver", "AZ": "America/Phoenix", "NV": "America/Los_Angeles"}
STATUS_LABEL = {"verified": "Official", "sourced": "Mapped data", "estimated": "Estimated", "unverified": "Unverified"}


def hav_mi(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def nodash(s):
    return (s or "").replace(" \u2014 ", ", ").replace("\u2014", ", ").replace("\u2013", "-")


def load(path):
    doc = json.load(open(path))
    out = []
    for h in doc["hikes"]:
        if h.get("review_status") != "approved" or h["hidden_by_default"] or len(h["geometry"]) < 2:
            continue
        th = h["trailhead"]
        h = dict(h)
        h["name"] = nodash(h["name"])
        h["path"] = f'/h/{h["slug"]}/'
        h["tz"] = TZ.get(h["state"] or "UT", "America/Denver")
        h["dir_google"] = f'https://www.google.com/maps/dir/?api=1&destination={th["lat"]:.6f},{th["lon"]:.6f}'
        h["dir_apple"] = f'https://maps.apple.com/?daddr={th["lat"]:.6f},{th["lon"]:.6f}&dirflg=d'
        d = h["distance"]
        h["miles"] = d["value"]
        h["diff"] = (h["difficulty"] or {}).get("value") or "Not rated"
        h["place"] = h["area"] or ""
        h["dogs_ok"] = (h["dogs"] or {}).get("value")
        h["seasons"] = (h["season"] or {}).get("value") or []
        out.append(h)
    out.sort(key=lambda h: (h["town"], h["name"]))
    return out, doc.get("attribution", {})


def badge(status):
    if status in ("estimated", "unverified"):
        return f'<span class="est {status}">{STATUS_LABEL[status]}</span>'
    if status == "verified":
        return '<span class="est ok">Official</span>'
    return ""


def profile_svg(h, w=340, ht=120):
    p = h["profile"] or []
    if len(p) < 2:
        return ""
    xs = [a for a, _ in p]
    ys = [b for _, b in p]
    x0, x1, y0, y1 = 0, xs[-1] or 1, min(ys), max(ys)
    if y1 - y0 < 50:
        pad = (50 - (y1 - y0)) / 2
        y0, y1 = y0 - pad, y1 + pad
    L, R, T, B = 40, 8, 10, 22
    X = lambda v: L + (v - x0) / (x1 - x0) * (w - L - R)  # noqa: E731
    Y = lambda v: T + (1 - (v - y0) / (y1 - y0)) * (ht - T - B)  # noqa: E731
    pts = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in p)
    area = f"{X(xs[0]):.1f},{ht - B} {pts} {X(xs[-1]):.1f},{ht - B}"
    lab = (f'Elevation profile: starts at {ys[0]:,} ft, high point {max(ys):,} ft, low point {min(ys):,} ft '
           f'over {xs[-1]:.1f} mi one way')
    return (f'<svg class="prof" viewBox="0 0 {w} {ht}" role="img" aria-label="{esc(lab)}">'
            f'<polygon points="{area}" fill="var(--sky-50)"/><polyline points="{pts}" fill="none" stroke="var(--sky-ink)" stroke-width="2"/>'
            f'<line x1="{L}" y1="{ht - B}" x2="{w - R}" y2="{ht - B}" stroke="var(--line)"/>'
            f'<text x="{L - 4}" y="{Y(max(ys)) + 4:.0f}" text-anchor="end">{max(ys):,}</text>'
            f'<text x="{L - 4}" y="{Y(min(ys)) + 4:.0f}" text-anchor="end">{min(ys):,}</text>'
            f'<text x="{L}" y="{ht - 6}">0 mi</text><text x="{w - R}" y="{ht - 6}" text-anchor="end">{xs[-1]:.1f} mi</text></svg>')


def route_svg(h, w=320, ht=200):
    """Static route preview (no tiles): used as the map placeholder and when JS is off."""
    g = h["geometry"]
    la0, lo0, la1, lo1 = h["bbox"]
    k = math.cos(math.radians((la0 + la1) / 2))
    dx, dy = max((lo1 - lo0) * k, 1e-4), max(la1 - la0, 1e-4)
    s = min((w - 40) / dx, (ht - 40) / dy)
    ox, oy = (w - dx * s) / 2, (ht - dy * s) / 2
    pts = " ".join(f"{ox + (lo - lo0) * k * s:.1f},{ht - (oy + (la - la0) * s):.1f}" for la, lo in g)
    sx, sy = ox + (h["trailhead"]["lon"] - lo0) * k * s, ht - (oy + (h["trailhead"]["lat"] - la0) * s)
    return (f'<svg class="routeprev" viewBox="0 0 {w} {ht}" role="img" aria-label="Route shape of {esc(h["name"])}">'
            f'<rect width="{w}" height="{ht}" fill="#f5ede1"/><polyline points="{pts}" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<polyline points="{pts}" fill="none" stroke="#b8461b" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="7" fill="#213a5c" stroke="#fff" stroke-width="3"/></svg>')


def gpx(h, site_url):
    osm = any(s["src"].startswith("osm") for s in h["sources"])
    pts = "".join(f'<trkpt lat="{la}" lon="{lo}"/>' for la, lo in h["geometry"])
    lic = "Route geometry (c) OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright). " if osm else ""
    lic += "Other data: " + ", ".join(sorted({s["name"] for s in h["sources"] if not s["src"].startswith("osm") and s["src"] != "legacy"})) + " (public / open data)."
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Out N About Southern Utah" xmlns="http://www.topografix.com/GPX/1/1">'
            f'<metadata><name>{xesc(h["name"])}</name><desc>{xesc(lic)} Estimated route, check conditions before you go.</desc>'
            f'<link href="{xesc(site_url + h["path"])}"><text>Out N About</text></link></metadata>'
            f'<wpt lat="{h["trailhead"]["lat"]}" lon="{h["trailhead"]["lon"]}"><name>{xesc(h["trailhead"]["name"] or "Start")}</name></wpt>'
            f'<trk><name>{xesc(h["name"])}</name><trkseg>{pts}</trkseg></trk></gpx>\n')


def share_png(h, out_path, demo):
    """1200x630 Open Graph / share card: route line, name, key numbers. Cached by content hash."""
    from PIL import Image, ImageDraw, ImageFont
    key = hashlib.sha1(json.dumps([h["name"], h["geometry"], h["miles"], (h["climb"] or {}).get("value"), h["diff"], h["place"], demo]).encode()).hexdigest()[:16]
    cached = os.path.join(CACHE, key + ".png")
    if not os.path.exists(cached):
        W, H = 1200, 630
        im = Image.new("RGB", (W, H), "#fdf9f3")
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((700, 40, 1160, 590), 36, fill="#f5ede1")
        g = h["geometry"]
        la0, lo0, la1, lo1 = h["bbox"]
        k = math.cos(math.radians((la0 + la1) / 2))
        dx, dy = max((lo1 - lo0) * k, 1e-4), max(la1 - la0, 1e-4)
        s = min(380 / dx, 470 / dy)
        ox, oy = 700 + (460 - dx * s) / 2, 40 + (550 - dy * s) / 2
        P = [(ox + (lo - lo0) * k * s, 40 + 550 - (oy - 40 + (la - la0) * s)) for la, lo in g]
        d.line(P, fill="#ffffff", width=16, joint="curve")
        d.line(P, fill="#b8461b", width=8, joint="curve")
        sx = ox + (h["trailhead"]["lon"] - lo0) * k * s
        sy = 40 + 550 - (oy - 40 + (h["trailhead"]["lat"] - la0) * s)
        d.ellipse((sx - 14, sy - 14, sx + 14, sy + 14), fill="#213a5c", outline="#ffffff", width=5)
        def font(f, size, wght):
            ft = ImageFont.truetype(f, size, layout_engine=ImageFont.Layout.BASIC)
            try:
                axes = ft.get_variation_axes()
                vals = []
                for ax in axes:
                    nm = ax.get("name")
                    nm = nm.decode() if isinstance(nm, bytes) else str(nm)
                    vals.append(wght if "eight" in nm else ax.get("default", ax.get("minimum")))
                ft.set_variation_by_axes(vals)
            except Exception:
                pass
            return ft
        fs, fb, fm = font(F_SERIF, 64, 700), font(F_SANS, 30, 700), font(F_SANS, 26, 500)
        logo = Image.open(os.path.join(HERE, "src/assets/logo-circle.png")).convert("RGBA").resize((84, 84))
        im.paste(logo, (60, 52), logo)
        d.text((162, 62), "Out N About", font=font(F_SERIF, 36, 700), fill="#213a5c")
        d.text((162, 104), "Southern Utah hikes", font=fm, fill="#2f6f9f")
        words, lines, cur = h["name"].split(), [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if d.textlength(t, font=fs) > 600 and cur:
                lines.append(cur); cur = wd
            else:
                cur = t
        lines.append(cur)
        y = 190
        for ln in lines[:3]:
            d.text((60, y), ln, font=fs, fill="#213a5c"); y += 74
        d.text((60, y + 10), (h["place"] or "Near " + h["town"])[:44], font=fm, fill="#5b6b80")
        stats = [f'{h["miles"]} mi', f'{(h["climb"] or {}).get("value", "-"):,} ft climb' if h["climb"] else "", h["diff"]]
        x = 60
        for st in [s for s in stats if s]:
            tw = d.textlength(st, font=fb)
            d.rounded_rectangle((x, 520, x + tw + 40, 572), 26, fill="#fde5d8")
            d.text((x + 20, 528), st, font=fb, fill="#b8461b"); x += tw + 56
        if demo:
            d.rounded_rectangle((990, 60, 1140, 100), 20, fill="#fff4c2")
            d.text((1008, 66), "DEMO DATA", font=font(F_SANS, 22, 800), fill="#6b5200")
        d.text((712, 596), "Map data (c) OpenStreetMap contributors and public agency data", font=font(F_SANS, 15, 400), fill="#5b6b80")
        im.save(cached, optimize=True)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    import shutil
    shutil.copy(cached, out_path)


def nearby_events(h, evs, n=4, radius_mi=25):
    th = (h["trailhead"]["lat"], h["trailhead"]["lon"])
    near = [(hav_mi(th, (e["lat"], e["lon"])), e) for e in evs if e.get("lat") and e.get("lon")]
    near = sorted([x for x in near if x[0] <= radius_mi], key=lambda x: (x[1]["ics"]["start"], x[0]))
    return near[:n]
