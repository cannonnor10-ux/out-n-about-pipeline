"""Tiny stand-in for Supabase auth + REST used by tests/test_review_login.py. Not for production."""
import json
import os
import secrets
import sys

from flask import Flask, jsonify, request

app = Flask(__name__)
ANON = "mock-anon-key"
USERS = {}      # token -> email
SENT = []       # magic links "sent"
ROWS = []


def _auth():
    if request.headers.get("apikey") != ANON:
        return None, ("bad apikey", 401)
    tok = request.headers.get("Authorization", "").replace("Bearer ", "")
    return USERS.get(tok), None


@app.post("/auth/v1/otp")
def otp():
    if request.headers.get("apikey") != ANON:
        return ("bad apikey", 401)
    d = request.get_json()
    tok = secrets.token_hex(16)
    USERS[tok] = d["email"]
    SENT.append({"email": d["email"], "link": d["options"]["email_redirect_to"] + "#access_token=" + tok})
    return jsonify({})


@app.get("/auth/v1/user")
def user():
    email, err = _auth()
    if err:
        return err
    return (jsonify({"email": email}) if email else (jsonify({"msg": "invalid"}), 401))


@app.post("/rest/v1/review_decisions")
def insert():
    email, err = _auth()
    if err or not email:
        return ("unauthorized", 401)
    allowed = set(os.environ.get("MOCK_REVIEWERS", "").split(","))
    if email not in allowed:  # stands in for the RLS policy
        return ("rls", 403)
    ROWS.append(dict(request.get_json(), reviewer_email=email))
    return ("", 201)


@app.get("/_test/sent")
def sent():
    return jsonify(SENT)


@app.get("/_test/rows")
def rows():
    return jsonify(ROWS)


if __name__ == "__main__":
    app.run(port=int(sys.argv[1]))
