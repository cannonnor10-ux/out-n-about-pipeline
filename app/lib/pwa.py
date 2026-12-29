"""PWA files: manifest, icons, service worker, favicon, sitemap, robots, QR."""
import hashlib
import io
import json
import os

from .ui import asset_url

import segno
from PIL import Image

LOGO = "/workspace/ona/app/src/assets/logo-circle.png"
CREAM = (253, 249, 243, 255)


def qr_svg(url):
    q = segno.make(url, error="m")
    buf = io.BytesIO()
    q.save(buf, kind="svg", scale=6, border=2, dark="#213a5c", light="#ffffff", xmldecl=False, svgns=True, omitsize=True, title=f"QR code: {url}")
    return buf.getvalue().decode()


def _icon(size, pad, bg=CREAM):
    logo = Image.open(LOGO).convert("RGBA")
    canvas = Image.new("RGBA", (size, size), bg)
    inner = int(size * (1 - 2 * pad))
    # white disc behind the round badge, like the app bar
    disc = Image.new("RGBA", (inner, inner), (0, 0, 0, 0))
    from PIL import ImageDraw
    ImageDraw.Draw(disc).ellipse((0, 0, inner - 1, inner - 1), fill=(255, 255, 255, 255))
    canvas.alpha_composite(disc, ((size - inner) // 2, (size - inner) // 2))
    lg = logo.resize((int(inner * 0.96), int(inner * 0.96)), Image.LANCZOS)
    canvas.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    return canvas


def write_all(out, S, pages, demo):
    icons = os.path.join(out, "icons")
    os.makedirs(icons, exist_ok=True)
    _icon(192, 0.04).save(os.path.join(icons, "icon-192.png"))
    _icon(512, 0.04).save(os.path.join(icons, "icon-512.png"))
    _icon(512, 0.14).save(os.path.join(icons, "maskable-512.png"))
    _icon(180, 0.06).convert("RGB").save(os.path.join(icons, "apple-touch-icon.png"))
    _icon(64, 0.0, bg=(0, 0, 0, 0)).save(os.path.join(out, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    # default share image 1200x630
    og = Image.new("RGB", (1200, 630), CREAM[:3])
    og.paste(_icon(420, 0.0).convert("RGB"), (390, 105))
    og.save(os.path.join(out, "assets", "og-default.png"))

    manifest = {
        "name": "Out N About Southern Utah", "short_name": "Out N About", "start_url": "/?source=pwa", "scope": "/",
        "display": "standalone", "background_color": "#fdf9f3", "theme_color": "#213a5c",
        "description": "Family-friendly events, hikes and local finds across southern Utah.",
        "icons": [{"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        "shortcuts": [{"name": "This weekend", "url": "/events.html#when=weekend"}, {"name": "Hikes map", "url": "/map.html#hikes"},
                      {"name": "Events", "url": "/events.html"}],
    }
    json.dump(manifest, open(os.path.join(out, "manifest.webmanifest"), "w"), indent=1)

    shell = ["/", "/events.html", "/map.html", "/trails.html", "/saved.html", "/local.html", "/links.html", "/offline.html",
             "/manifest.webmanifest", "/favicon.ico", "/icons/icon-192.png", "/icons/apple-touch-icon.png"]
    for root, _, files in os.walk(os.path.join(out, "assets")):
        for f in files:
            if f.endswith((".css", ".js", ".woff2", ".png", ".webp")) and "images" not in root:
                shell.append("/" + os.path.relpath(os.path.join(root, f), out))
    h = hashlib.sha1()
    for p in sorted(shell):
        fp = os.path.join(out, p.lstrip("/") or "index.html")
        fp = os.path.join(out, "index.html") if p == "/" else fp
        if os.path.isfile(fp):
            h.update(open(fp, "rb").read())
    version = h.hexdigest()[:10]
    sw = open(os.path.join(os.path.dirname(__file__), "sw.template.js")).read()
    sw = sw.replace("__VERSION__", version).replace("__SHELL__", json.dumps(sorted({asset_url(p) for p in shell}), indent=1))
    open(os.path.join(out, "sw.js"), "w").write(sw)

    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{S.abs(p)}</loc></url>" for p in pages]
    sm.append("</urlset>")
    open(os.path.join(out, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    robots = ("# Demo build: keep search engines out until launch\nUser-agent: *\nDisallow: /\n" if demo else "User-agent: *\nAllow: /\n")
    open(os.path.join(out, "robots.txt"), "w").write(robots + f"Sitemap: {S.abs('/sitemap.xml')}\n")
    return version
