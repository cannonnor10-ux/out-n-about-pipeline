"""Login for the review screens: Supabase email magic links + an allowlist. Nothing is reachable without a session.

Env:
  SUPABASE_URL, SUPABASE_ANON_KEY   Supabase project (anon key is safe for browsers; RLS protects data)
  REVIEW_ALLOWLIST                  comma separated emails (Cannon, Carrol). Also enforced in Postgres (public.reviewers).
  REVIEW_SECRET                     random string that signs the session cookie
  REVIEW_PUBLIC_URL                 where the review screen is served (magic link returns here)
  ONA_REVIEW_LOCAL_DEV=1            only for 127.0.0.1 without Supabase: no login, shown as "Local dev, no login"
"""
import os
import time

import requests
from flask import abort, jsonify, redirect, render_template_string, request, session, url_for

OPEN = {"login", "login_post", "auth_callback", "auth_session", "static", "healthz"}
TTL = 8 * 3600


def allowlist():
    return {e.strip().lower() for e in os.environ.get("REVIEW_ALLOWLIST", "").split(",") if e.strip()}


def mode():
    if os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_ANON_KEY") and os.environ.get("REVIEW_SECRET") and allowlist():
        return "supabase"
    if os.environ.get("ONA_REVIEW_LOCAL_DEV") == "1":
        return "local-dev"
    return "locked"


LOGIN = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sign in · Out N About review</title><link rel="stylesheet" href="/static/review.css"></head><body>
<header class="bar"><img src="/static/logo-circle.png" alt=""><div><h1>Out N About review</h1><p>For Cannon and Carrol only</p></div></header>
<main style="max-width:420px;margin:24px auto;padding:0 16px">
{% if msg %}<div class="flash" role="status">{{ msg }}</div>{% endif %}
{% if locked %}<div class="empty"><h2>Review is locked</h2><p>Login is not configured on this server, so nothing here is available.</p></div>
{% else %}<form method="post" action="/login"><label>Your email<input name="email" type="email" autocomplete="email" required></label>
<button class="btn primary" type="submit" style="margin-top:12px">Email me a sign-in link</button></form>{% endif %}
</main></body></html>"""
CALLBACK = """<!doctype html><meta charset="utf-8"><title>Signing in</title><p id="m">Signing you in…</p>
<script>
const p = new URLSearchParams(location.hash.slice(1));
const t = p.get('access_token');
if (!t) { document.getElementById('m').textContent = 'That sign-in link did not work. Ask for a new one.'; }
else fetch('/auth/session', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({access_token: t})})
  .then(r => r.ok ? location.replace('/') : r.text().then(x => { document.getElementById('m').textContent = x; }));
</script>"""


def init(app):
    app.secret_key = os.environ.get("REVIEW_SECRET") or os.urandom(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=os.environ.get("REVIEW_PUBLIC_URL", "").startswith("https"))

    @app.before_request
    def guard():
        m = mode()
        if request.endpoint in OPEN:
            return None
        if m == "local-dev":
            if request.remote_addr not in ("127.0.0.1", "::1"):
                abort(403)
            return None
        if m == "locked":
            return redirect(url_for("login"))
        s = session.get("u")
        if not s or s.get("exp", 0) < time.time() or s.get("email", "").lower() not in allowlist():
            session.clear()
            if request.method != "GET" or request.headers.get("Accept", "").startswith("application/json"):
                abort(401)
            return redirect(url_for("login"))
        return None

    @app.after_request
    def headers(resp):
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Frame-Options"] = "DENY"
        return resp

    @app.context_processor
    def ctx():
        return {"reviewer": reviewer(), "login_mode": mode()}

    @app.get("/healthz")
    def healthz():
        return jsonify(ok=True, mode=mode())

    @app.get("/login")
    def login():
        return render_template_string(LOGIN, msg=request.args.get("msg"), locked=mode() == "locked")

    @app.post("/login")
    def login_post():
        if mode() != "supabase":
            abort(403)
        email = (request.form.get("email") or "").strip().lower()
        # same answer either way so the form does not reveal who is on the list
        if email in allowlist():
            requests.post(os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/otp",
                          params={"redirect_to": os.environ.get("REVIEW_PUBLIC_URL", request.host_url).rstrip("/") + "/auth/callback"},
                          json={"email": email, "create_user": False},
                          headers={"apikey": os.environ["SUPABASE_ANON_KEY"]}, timeout=30)
        return redirect(url_for("login", msg="If that email can review, a sign-in link is on its way."))

    @app.get("/auth/callback")
    def auth_callback():
        return CALLBACK

    @app.post("/auth/session")
    def auth_session():
        if mode() != "supabase":
            abort(403)
        tok = (request.get_json(silent=True) or {}).get("access_token", "")
        r = requests.get(os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/user",
                         headers={"apikey": os.environ["SUPABASE_ANON_KEY"], "Authorization": "Bearer " + tok}, timeout=30)
        email = (r.json().get("email") or "").lower() if r.ok else ""
        if not email or email not in allowlist():
            return ("This email is not on the review list.", 403)
        session.clear()
        session["u"] = {"email": email, "exp": time.time() + TTL, "tok": tok}
        return jsonify(ok=True)

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login", msg="Signed out."))


def reviewer():
    return (session.get("u") or {}).get("email") or ("local-dev" if mode() == "local-dev" else None)


def token():
    return (session.get("u") or {}).get("tok")
