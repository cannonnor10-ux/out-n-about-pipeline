import os
"""Shared markup: icons, illustrated scenes, page shell, tab bar."""
import hashlib
from functools import lru_cache
import html
import json

@lru_cache(maxsize=None)
def asset_url(path):
    """Keep HTML and its scripts/styles in sync for existing cache-first installations."""
    if path not in ("/assets/app.js", "/assets/desert.js", "/assets/desert.css", "/assets/calendar.js"):
        return path
    with open(os.path.join(os.path.dirname(__file__), "..", "src", path.lstrip("/")), "rb") as f:
        return path + "?v=" + hashlib.sha256(f.read()).hexdigest()[:12]


esc = html.escape
HANDLE = "@out.n.about.southern.utah"
IG_URL = "https://www.instagram.com/out.n.about.southern.utah/"

I = {
    'moon': 'M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z',
    'profile': 'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21v-1a8 6 0 1 1 16 0v1',
    'home': 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
    'cal': 'M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z',
    'calplus': 'M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM12 13v6M9 16h6',
    'map': 'M9 4v16M15 4v16M3 7l6-3 6 3 6-3v13l-6 3-6-3-6 3z',
    'heart': 'M12 20.5s-7.5-4.6-9.4-9.4A5.2 5.2 0 0 1 12 6.3a5.2 5.2 0 0 1 9.4 4.8c-1.9 4.8-9.4 9.4-9.4 9.4z',
    'store': 'M3 9l1.5-5h15L21 9M3 9h18M3 9v1a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0V9M5 13v8h14v-8M10 21v-5h4v5',
    'pin': 'M12 22s8-7.5 8-13a8 8 0 1 0-16 0c0 5.5 8 13 8 13zM12 11.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z',
    'search': 'M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM21 21l-4.3-4.3',
    'share': 'M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7M16 6l-4-4-4 4M12 2v13',
    'nav': 'M3 11l19-9-9 19-2-8-8-2z',
    'ext': 'M14 3h7v7M10 14 21 3M21 14v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5',
    'sun': 'M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4',
    'alert': 'M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01',
    'locate': 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v3M12 19v3M2 12h3M19 12h3',
    'chev': 'M9 18l6-6-6-6', 'back': 'M15 18l-6-6 6-6', 'down': 'M6 9l6 6 6-6',
    'x': 'M18 6 6 18M6 6l12 12', 'check': 'M20 6 9 17l-5-5',
    'clock': 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 6v6l4 2',
    'drop': 'M12 2.7 6.3 9.4a7 7 0 1 0 11.4 0z',
    'signal': 'M2 20h.01M7 20v-4M12 20v-8M17 20V8M22 4v16',
    'park': 'M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM9 17V7h4a3 3 0 0 1 0 6H9',
    'tree': 'M12 22v-5M12 2 5 12h4l-3 5h12l-3-5h4z',
    'tag': 'M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8zM7 7h.01',
    'ig': 'M7 2h10a5 5 0 0 1 5 5v10a5 5 0 0 1-5 5H7a5 5 0 0 1-5-5V7a5 5 0 0 1 5-5zM16 11.4A4 4 0 1 1 12.6 8 4 4 0 0 1 16 11.4zM17.5 6.5h.01',
    'dl': 'M12 3v12M7 10l5 5 5-5M5 21h14',
    'link': 'M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7',
    'layers': 'M12 2 2 7l10 5 10-5zM2 17l10 5 10-5M2 12l10 5 10-5',
    'ticket': 'M3 8V6a1 1 0 0 1 1-1h16a1 1 0 0 1 1 1v2a2 2 0 0 0 0 4v2a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-2a2 2 0 0 0 0-4zM13 5v14',
    'plus': 'M12 5v14M5 12h14', 'lock': 'M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4',
}
PAL = {  # sky top, sky bottom, sun/moon, far mesa, near mesa, foreground
    'dawn': ('#fbd3bd', '#fdf0e4', '#ee6b3b', '#c9603b', '#9c4a33', '#213a5c'),
    'day': ('#9fcbe8', '#e5f1f9', '#f8c26a', '#d9774f', '#b45a3c', '#7a3b2a'),
    'sunset': ('#c4553a', '#fbd3a8', '#fff1d6', '#a8503a', '#7d3e3a', '#213a5c'),
    'night': ('#14213a', '#2c4770', '#fdf9f3', '#5b4256', '#33293d', '#101a2e'),
    'dusk': ('#213a5c', '#c46a5a', '#f3a06b', '#7d3e3a', '#4b2c3a', '#1b2d48'),
    'sage': ('#cfe3d6', '#f4efe4', '#ee6b3b', '#9db49f', '#6d8a74', '#213a5c'),
}
STARS = [(22, 18, 1.4), (48, 40, 1), (70, 14, 1.2), (96, 52, 0.9), (120, 26, 1.5), (150, 10, 1), (168, 44, 1.1),
         (196, 22, 0.9), (246, 16, 1.3), (268, 50, 1), (292, 28, 1.4), (308, 62, 0.9), (34, 70, 0.9), (136, 72, 1)]
MESAS = (
    '<path d="M0 132 L40 122 L58 96 L104 96 L116 120 L160 126 L176 108 L214 108 L226 128 L320 118 L320 200 L0 200Z" fill="{m1}"/>'
    '<path d="M0 156 L70 146 L92 128 L130 130 L150 150 L230 140 L262 122 L300 124 L320 140 L320 200 L0 200Z" fill="{m2}"/>'
    '<path d="M0 178 Q80 160 160 176 T320 170 L320 200 L0 200Z" fill="{m3}"/>')


def _scene_body(kind, uid):
    a, b, sun, m1, m2, m3 = PAL[kind]
    g = f'<linearGradient id="g{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
    sky = f'<rect width="320" height="200" fill="url(#g{uid})"/>'
    if kind == 'night':
        stars = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fdf9f3" opacity="{.55 + r / 4:.2f}"/>' for x, y, r in STARS)
        # crescent moon: a cream disc with a sky-colored disc offset over it
        body = (f'<defs>{g}<mask id="mk{uid}"><rect width="320" height="200" fill="#fff"/><circle cx="243" cy="44" r="19" fill="#000"/></mask></defs>'
                f'{sky}{stars}<circle cx="232" cy="52" r="26" fill="#fdf9f3" opacity=".12"/>'
                f'<circle cx="232" cy="52" r="18" fill="{sun}" mask="url(#mk{uid})"/>')
    elif kind == 'sunset':
        body = (f'<defs>{g}<radialGradient id="rg{uid}" cx="210" cy="124" r="120" gradientUnits="userSpaceOnUse">'
                f'<stop offset="0" stop-color="#ffd9a0" stop-opacity=".95"/><stop offset=".35" stop-color="#ee6b3b" stop-opacity=".55"/>'
                f'<stop offset="1" stop-color="#ee6b3b" stop-opacity="0"/></radialGradient></defs>'
                f'{sky}<rect width="320" height="200" fill="url(#rg{uid})"/><circle cx="210" cy="124" r="30" fill="{sun}"/>')
    else:
        body = f'<defs>{g}</defs>{sky}<circle cx="210" cy="112" r="34" fill="{sun}" opacity=".95"/>'
    return body + MESAS.format(m1=m1, m2=m2, m3=m3)


def ic(name, cls=""):
    return f'<svg class="i {cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="{I[name]}"/></svg>'


def scene(kind):
    return f'<svg class="scene" viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><use href="#sky-{kind}"/></svg>'


def scene_inline(kind, uid):
    return f'<svg class="scene" viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{_scene_body(kind, "i" + str(uid))}</svg>'


def scene_defs():
    out = [f'<symbol id="sky-{k}" viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice">{_scene_body(k, "-" + k)}</symbol>' for k in PAL]
    return '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' + "".join(out) + "</svg>"


TABS = [("Home", "home", "/"), ("Events", "cal", "/events.html"), ("Map", "map", "/map.html"),
        ("Saved", "heart", "/saved.html"), ("Local", "store", "/local.html")]


def tabbar(active, public=False):
    return '<nav class="tabbar" aria-label="Main"><svg class="shore" viewBox="0 0 400 34" preserveAspectRatio="none" aria-hidden="true"><path d="M0 21Q64 -6 170 13T400 9V35H0Z" fill="var(--dune)"/><path d="M0 18C137 -14 237 49 400 14V35H0Z" fill="var(--nav)" stroke="var(--rule)" stroke-width="1"/></svg>' + "".join(
        f'<a class="tab {"on" if t == active else ""}" href="{h}"{" hidden data-member" if t == "Saved" else ""}{" aria-current=page" if t == active else ""}><span class="pill">{ic(i)}</span>{t}</a>'
        for t, i, h in TABS if not (public and t == "Local")) + "</nav>"


class Site:
    def __init__(self, url, demo, built_label, public=False):
        self.url = url.rstrip("/")
        self.demo = demo
        self.public = public  # live site: no Local tab (sample businesses are hidden)
        self.built_label = built_label
        # cookie-free click counter (Supabase RPC count_click). Unset means no counting at all.
        self.count_url = os.environ.get("ONA_COUNT_URL", "")
        self.count_key = os.environ.get("ONA_COUNT_KEY", "")
        self.backend = os.environ.get("SUPABASE_URL","").rstrip("/") or self.count_url.split("/rest/v1/")[0]
        self.publishable = os.environ.get("SUPABASE_ANON_KEY","") or self.count_key

    def abs(self, path):
        return self.url + path

    def page(self, path, title, body, active=None, desc="", og_image="/assets/og-default.png", page_id="",
             data=None, extra_head="", scripts=(), og_type="website", noindex=False):
        canon = self.abs(path)
        full_title = f"{title} · Out N About Southern Utah" if title != "Out N About Southern Utah" else title
        desc = desc or "Family-friendly events, hikes and local finds across southern Utah, updated daily."
        demo = ('<div class="demoflag" role="note"><b>Preview</b> Events and hikes are added automatically from public sources. '
                'Businesses are samples.</div>') if self.demo else ""
        data_tag = f'<script id="ona-data" type="application/json">{json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}</script>' if data is not None else ""
        sc = "".join(f'<script src="{asset_url(s)}" defer></script>' for s in ("/assets/account.js", "/assets/app.js", "/assets/desert.js", *scripts))
        if page_id == "events":
            sc = f'<script src="{asset_url("/assets/calendar.js")}" defer></script>' + sc
        robots = '<meta name="robots" content="noindex">' if (noindex or self.demo) else ""
        return f'''<!doctype html><html lang="en" data-tiles="/tiles/region.pmtiles"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(full_title)}</title><meta name="description" content="{esc(desc)}">{robots}
<link rel="canonical" href="{canon}"><meta name="theme-color" content="#213a5c">
<meta property="og:site_name" content="Out N About Southern Utah"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="{self.abs(og_image)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" href="/icons/icon-192.png"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Out N About">
<link rel="preload" href="/assets/fonts/Inter-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/Fraunces-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/app.css">{extra_head}
<link rel="stylesheet" href="{asset_url('/assets/desert.css')}">
<script>try{{if(localStorage.getItem('ona.account.v1'))document.documentElement.classList.add('restoring');if(localStorage.getItem('ona.theme')==='night')document.documentElement.classList.add('night')}}catch(e){{}}</script>
</head><body data-backend="{esc(self.backend)}" data-key="{esc(self.publishable)}" data-page="{page_id}"{' data-public="1"' if self.public else ""}{' class="demo"' if self.demo else ""}{f' data-count="{esc(self.count_url)}" data-count-key="{esc(self.count_key)}"' if self.count_url else ""}>
{scene_defs()}{demo}{body}{tabbar(active, self.public) if active is not None else ""}
<div class="toast" id="toast" role="status" aria-live="polite"></div>{data_tag}{sc}</body></html>'''


def appbar():
    return f'''<header class="appbar"><a class="brand" href="/"><img src="/assets/logo-circle.png" alt="Out N About logo" width="42" height="42"><div><b>Out N About</b><span>Southern Utah</span></div></a>
<div class="row gap8"><a class="iconbtn" href="/events.html#search" aria-label="Search events">{ic("search")}</a>
<button type="button" class="iconbtn" data-theme aria-label="Switch theme">{ic("moon")}</button>
<button type="button" class="iconbtn" data-account aria-label="Sign in">{ic("profile")}<span class="badge" data-saved-count hidden>0</span></button></div></header>'''


def empty_block(title, text, cta=None, emo="🌵"):
    c = f'<a class="btn primary" href="{cta[1]}">{cta[0]}</a>' if cta else ""
    return f'<div class="empty"><div class="emo">{emo}</div><h2>{title}</h2><p>{text}</p>{c}</div>'


def backbar(share_title, share_url, save=None):
    sv = (f'<button class="iconbtn glass" data-save=\'{esc(json.dumps(save))}\' aria-label="Save" aria-pressed="false">{ic("heart")}</button>' if save else "")
    return (f'<div class="heroBtns"><a class="iconbtn glass" href="/" data-back aria-label="Back">{ic("back")}</a>'
            f'<div class="row gap8"><button class="iconbtn glass" data-share-url="{esc(share_url)}" data-share-title="{esc(share_title)}" aria-label="Share">{ic("share")}</button>{sv}</div></div>')
