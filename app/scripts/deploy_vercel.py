"""Deploy app/dist to the Vercel project out-n-about-southern-utah through the REST API.

Token comes from $VERCEL_TOKEN only and is never printed or written. Run only after tests pass:
    bash -lc '/workspace/ona/pipeline/.venv/bin/python scripts/deploy_vercel.py'
Copies dist/ into deploy/ (keeps deploy/vercel.json), skips build-report.json, uploads new files by SHA1,
creates a production deployment and waits until it is READY.
"""
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import sys
import time

import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST, DEP = os.path.join(HERE, "dist"), os.path.join(HERE, "deploy")
PROJECT = "out-n-about-southern-utah"
TOK = os.environ.get("VERCEL_TOKEN")
if not TOK:
    sys.exit("VERCEL_TOKEN not set")
H = {"Authorization": "Bearer " + TOK}


def stage():
    if os.environ.get("ONA_SKIP_STAGE"):
        return
    keep = open(os.path.join(DEP, "vercel.json")).read()
    shutil.rmtree(DEP)
    shutil.copytree(DIST, DEP, ignore=shutil.ignore_patterns("build-report.json"))
    open(os.path.join(DEP, "vercel.json"), "w").write(keep)


def files():
    out = []
    for root, _, fs in os.walk(DEP):
        for f in fs:
            p = os.path.join(root, f)
            b = open(p, "rb").read()
            out.append({"file": os.path.relpath(p, DEP), "sha": hashlib.sha1(b).hexdigest(), "size": len(b), "path": p})
    return out


def upload(f):
    for i in range(4):
        try:
            r = requests.post("https://api.vercel.com/v2/files", data=open(f["path"], "rb").read(),
                              headers=dict(H, **{"x-vercel-digest": f["sha"], "Content-Type": "application/octet-stream"}), timeout=120)
            if r.status_code in (200, 201):
                return True
        except requests.RequestException:
            pass
        time.sleep(2 * (i + 1))
    return False


def create(body):
    for i in range(5):
        try:
            return requests.post("https://api.vercel.com/v13/deployments?skipAutoDetectionConfirmation=1", json=body, headers=H, timeout=300)
        except requests.RequestException as e:
            print("create retry", i, type(e).__name__, flush=True)
            time.sleep(10 * (i + 1))
    sys.exit("could not create deployment")


def main():
    stage()
    fl = files()
    print("files", len(fl), "MB", round(sum(f["size"] for f in fl) / 1e6, 1))
    body = {"name": PROJECT, "project": PROJECT, "target": "production", "projectSettings": {"framework": None, "buildCommand": "", "installCommand": "", "outputDirectory": "."},
            "files": [{"file": f["file"], "sha": f["sha"], "size": f["size"]} for f in fl]}
    r = create(body)
    if r.status_code == 400 and "missing_files" in r.text:
        missing = set(r.json()["error"].get("missing", []))
        todo = [f for f in fl if f["sha"] in missing]
        print("uploading", len(todo))
        with cf.ThreadPoolExecutor(8) as ex:
            bad = [f["file"] for f, ok in zip(todo, ex.map(upload, todo)) if not ok]
        if bad:
            sys.exit(f"upload failed for {len(bad)} files, e.g. {bad[:3]}")
        r = create(body)
    if r.status_code not in (200, 201):
        sys.exit(f"deploy failed {r.status_code}: {r.text[:300]}")
    d = r.json()
    print("deployment", d["id"], d.get("url"))
    for i in range(120):
        try:
            resp = requests.get(f"https://api.vercel.com/v13/deployments/{d['id']}", headers=H, timeout=60)
            s = resp.json()
        except (requests.RequestException, ValueError) as e:
            print("poll retry", i, type(e).__name__, flush=True)
            time.sleep(5)
            continue
        if s.get("readyState") in ("READY", "ERROR", "CANCELED"):
            print("state", s["readyState"], "aliases", s.get("alias"))
            return
        time.sleep(5)
    print("still building")


if __name__ == "__main__":
    main()
