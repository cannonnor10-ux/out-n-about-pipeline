"""Instagram share images per event: story 1080x1920 and post 1080x1350 (as in the v1 mockups).

Rendered with headless Chrome. Cached by content hash in cache/shareimg/ so rebuilds are fast.
"""
import hashlib
import html
import os
import shutil

from .ui import HANDLE, ic, scene_inline

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache", "shareimg")
ASSETS = "file:///workspace/ona/app/src/assets"


def card(e, story, demo, kicker):
    w, h = (1080, 1920) if story else (1080, 1350)
    s = 1 if story else .86
    css = f'''@font-face{{font-family:Fraunces;font-weight:400 800;src:url({ASSETS}/fonts/Fraunces-normal.woff2)}}
@font-face{{font-family:Inter;font-weight:400 800;src:url({ASSETS}/fonts/Inter-normal.woff2)}}
*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{w}px;height:{h}px;background:#fdf9f3;color:#213a5c;font-family:Inter,sans-serif;overflow:hidden}}
svg.i{{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}}
.scene{{display:block;width:100%;height:100%}}
.wrap{{position:absolute;inset:0;display:flex;flex-direction:column;padding:{110 if story else 64}px 80px {150 if story else 64}px}}
.wrap>*{{flex-shrink:0}}
.top{{display:flex;align-items:center;gap:22px}}
.top img{{width:{110*s:.0f}px;height:{110*s:.0f}px;border-radius:50%;background:#fff;box-shadow:0 0 0 3px #e8dfd1}}
.top b{{font-family:Fraunces,serif;font-size:{46*s:.0f}px;line-height:1.05;display:block}}
.top span{{font-size:{28*s:.0f}px;color:#2f6f9f;font-weight:700}}
.pic{{margin-top:{56 if story else 40}px;height:{720 if story else 560}px;border-radius:48px;overflow:hidden;position:relative;box-shadow:0 20px 60px rgba(33,58,92,.18);flex:none}}
.pic .k{{position:absolute;left:36px;top:36px;background:#ee6b3b;color:#1b2d48;font-weight:800;font-size:30px;letter-spacing:3px;padding:12px 26px;border-radius:999px;text-transform:uppercase}}
h1{{font-family:Fraunces,serif;font-weight:700;font-size:{116 if story else 92}px;line-height:1.02;margin-top:{60 if story else 36}px;letter-spacing:-1.5px;display:-webkit-box;-webkit-line-clamp:{3 if story else 2};-webkit-box-orient:vertical;overflow:hidden}}
h1.long{{font-size:{92 if story else 72}px}}
.meta{{margin-top:{30 if story else 20}px;font-size:{40 if story else 34}px;line-height:1.35;font-weight:600}}
.meta div{{display:flex;align-items:center;gap:18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}.meta svg{{width:{42 if story else 36}px;height:{42 if story else 36}px;color:#b8461b}}
.tags{{display:flex;gap:16px;margin-top:{30 if story else 22}px}}.tags span{{font-size:30px;font-weight:800;padding:12px 26px;border-radius:999px}}
.foot{{margin-top:auto;display:flex;align-items:center;justify-content:space-between;font-size:30px;font-weight:700;color:#4a5f7c}}
.sticker{{border:4px dashed #c9b79f;border-radius:28px;height:140px;display:grid;place-items:center;font-size:30px;color:#8a7760;font-weight:700;margin-top:48px}}
.demo{{position:absolute;top:36px;right:36px;background:#fff4c2;color:#6b5200;border:2px solid #e9d27a;font-size:24px;font-weight:800;letter-spacing:2px;padding:6px 18px;border-radius:999px}}'''
    t = []
    if e["free"]:
        t.append('<span style="background:#e3f3ea;color:#1f6b45">Free</span>')
    if e["family"]:
        t.append('<span style="background:#e8f2fa;color:#2f6f9f">Family friendly 👨‍👩‍👧</span>')
    t.append(f'<span style="background:#f5ede1;color:#213a5c">{e["emoji"]} {html.escape(e["cat_label"])}</span>')
    title = html.escape(e["title"])
    body = f'''{'<div class="demo">DEMO DATA</div>' if demo else ''}<div class="wrap"><div class="top"><img src="{ASSETS}/logo-circle.png"><div><b>Out N About</b><span>Southern Utah</span></div></div>
<div class="pic">{scene_inline(e["scene"], "x")}<span class="k">{html.escape(kicker)}</span></div>
<h1 class="{"long" if len(e["title"]) > 34 else ""}">{title}</h1>
<div class="meta"><div><svg class="i" viewBox="0 0 24 24"><path d="M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg> {html.escape(e["day"] + " · " + (e["range"] if e["hour"] >= 0 else "All day"))}</div>
<div><svg class="i" viewBox="0 0 24 24"><path d="M12 22s8-7.5 8-13a8 8 0 1 0-16 0c0 5.5 8 13 8 13zM12 11.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z"/></svg> {html.escape(e["place"] or "See details")}</div></div>
<div class="tags">{"".join(t)}</div>{'<div class="sticker">Add the link sticker here</div>' if story else ''}
<div class="foot"><span>{HANDLE}</span><span style="color:#b8461b">{'Save it on Out N About ♡' if story else 'Details: link in bio ♡'}</span></div></div>'''
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>'


def render(evs, out, demo, wk):
    from playwright.sync_api import sync_playwright
    os.makedirs(CACHE, exist_ok=True)
    done, todo = {}, []
    jobs = []
    for e in evs:
        kicker = "This weekend" if e["weekend"] else e["day"]
        for story in (True, False):
            doc = card(e, story, demo, kicker)
            h = hashlib.sha1(doc.encode()).hexdigest()[:16]
            jobs.append((e, story, doc, os.path.join(CACHE, f"{h}.png")))
    todo = [j for j in jobs if not os.path.exists(j[3])]
    if todo:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
            pages = {True: b.new_page(viewport={"width": 1080, "height": 1920}), False: b.new_page(viewport={"width": 1080, "height": 1350})}
            tmp = os.path.join(CACHE, "_tmp.html")
            for e, story, doc, path in todo:
                open(tmp, "w").write(doc)
                pg = pages[story]
                pg.goto("file://" + tmp)
                pg.evaluate("document.fonts.ready")
                pg.screenshot(path=path)
            b.close()
    for e, story, doc, path in jobs:
        dest = os.path.join(out, e["path"].lstrip("/"))
        os.makedirs(dest, exist_ok=True)
        qpath = path[:-4] + ".q.png"  # 256-color PNG, about a third of the size, same 1080 px dimensions
        if not os.path.exists(qpath):
            from PIL import Image
            Image.open(path).convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                                                     dither=Image.Dither.FLOYDSTEINBERG).save(qpath, optimize=True)
        shutil.copy(qpath, os.path.join(dest, "story.png" if story else "post.png"))
        done[e["id"]] = True
    print(f"share images: {len(jobs)} ({len(todo)} rendered, {len(jobs) - len(todo)} cached)")
    return done
