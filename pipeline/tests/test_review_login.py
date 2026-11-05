"""Login + shared-store test with the mock Supabase. Uses throwaway copies of the review state.
    /workspace/ona/pipeline/.venv/bin/python tests/test_review_login.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
checks = []


def ok(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  ({detail})"))


def wait(url):
    for _ in range(60):
        try:
            requests.get(url, timeout=1)
            return
        except requests.RequestException:
            time.sleep(0.25)


def main():
    tmp = tempfile.mkdtemp()
    ev, hk = os.path.join(tmp, "events"), os.path.join(tmp, "hikes")
    shutil.copytree(os.path.join(HERE, "data"), ev)
    shutil.copytree(os.path.join(HERE, "hikes", "data"), hk)
    env = dict(os.environ, MOCK_REVIEWERS="carrol@example.com,cannon@example.com")
    mock = subprocess.Popen([PY, os.path.join(HERE, "tests", "mock_supabase.py"), "5901"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    appenv = dict(env, SUPABASE_URL="http://127.0.0.1:5901", SUPABASE_ANON_KEY="mock-anon-key", REVIEW_SECRET="test-secret",
                  REVIEW_ALLOWLIST="carrol@example.com,cannon@example.com", REVIEW_PUBLIC_URL="http://127.0.0.1:5902",
                  ONA_DATA_DIR=ev, ONA_HIKES_DATA_DIR=hk, PORT="5902")
    appenv.pop("ONA_REVIEW_LOCAL_DEV", None)
    app = subprocess.Popen([PY, "app.py"], cwd=os.path.join(HERE, "review_ui"), env=appenv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    B, M = "http://127.0.0.1:5902", "http://127.0.0.1:5901"
    try:
        wait(B + "/healthz"); wait(M + "/_test/sent")
        ok("mode is supabase", requests.get(B + "/healthz").json()["mode"] == "supabase")
        for path in ("/", "/hikes", "/sponsors"):
            r = requests.get(B + path, allow_redirects=False)
            ok(f"{path} without login redirects to /login", r.status_code == 302 and "/login" in r.headers["Location"], r.status_code)
        r = requests.post(B + "/hikes/decide", data={"id": "x", "status": "approved"}, allow_redirects=False)
        ok("decide without login is refused", r.status_code in (401, 302), r.status_code)
        ok("noindex header", "noindex" in requests.get(B + "/login").headers.get("X-Robots-Tag", ""))
        s = requests.Session()
        s.post(B + "/login", data={"email": "stranger@example.com"})
        ok("non-allowlisted email gets no link", not requests.get(M + "/_test/sent").json())
        s.post(B + "/login", data={"email": "Carrol@example.com"})
        sent = requests.get(M + "/_test/sent").json()
        ok("allowlisted email gets a magic link", len(sent) == 1 and sent[0]["email"] == "carrol@example.com", sent)
        tok = sent[0]["link"].split("access_token=")[1]
        ok("callback page served", "access_token" in s.get(B + "/auth/callback").text)
        r = s.post(B + "/auth/session", json={"access_token": "forged"})
        ok("forged token refused", r.status_code == 403, r.status_code)
        r = s.post(B + "/auth/session", json={"access_token": tok})
        ok("real token creates session", r.ok, r.text)
        r = s.get(B + "/hikes")
        ok("review hikes opens after login", r.ok and "Signed in as carrol@example.com" in r.text, r.status_code)
        doc = json.load(open(os.path.join(hk, "hikes.json")))
        hid = next(h["id"] for h in doc["hikes"] if not h["hidden_by_default"])
        r = s.post(B + "/hikes/decide", data={"id": hid, "status": "approved"}, headers={"Accept": "application/json"})
        ok("decision saved", r.ok and r.json()["status"] == "approved", r.text[:200])
        rows = requests.get(M + "/_test/rows").json()
        ok("decision written to shared store as the reviewer", rows and rows[-1]["item_id"] == hid and rows[-1]["reviewer_email"] == "carrol@example.com", rows)
        st = json.load(open(os.path.join(hk, "review_state.json")))
        ok("local state updated with reviewer", st[hid]["status"] == "approved" and "carrol@example.com" in st[hid].get("note", ""), st[hid])
        s.post(B + "/logout")
        ok("after sign out the screen is closed again", s.get(B + "/", allow_redirects=False).status_code == 302)
        real = json.load(open(os.path.join(HERE, "hikes", "data", "review_state.json")))
        ok("real hike review state untouched", real[hid]["status"] == "pending")
    finally:
        app.terminate(); mock.terminate(); shutil.rmtree(tmp)
    # locked mode: no Supabase, no local-dev -> nothing opens; public host refused
    env2 = {k: v for k, v in os.environ.items() if not k.startswith(("SUPABASE", "REVIEW", "ONA_REVIEW"))}
    p = subprocess.run([PY, "app.py"], cwd=os.path.join(HERE, "review_ui"), env=dict(env2, REVIEW_HOST="0.0.0.0", PORT="5903"),
                       capture_output=True, text=True, timeout=30)
    ok("public host without login refuses to start", p.returncode != 0 and "Refusing" in (p.stderr + p.stdout), p.stderr[-200:])
    a3 = subprocess.Popen([PY, "app.py"], cwd=os.path.join(HERE, "review_ui"), env=dict(env2, PORT="5914"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait("http://127.0.0.1:5914/healthz")
        r = requests.get("http://127.0.0.1:5914/hikes", allow_redirects=False)
        ok("unconfigured server is locked", r.status_code == 302 and "Review is locked" in requests.get("http://127.0.0.1:5914/login").text)
    finally:
        a3.terminate()
    n = sum(c[1] for c in checks)
    print(f"{n}/{len(checks)} login checks passed")
    sys.exit(0 if n == len(checks) else 1)


if __name__ == "__main__":
    main()
