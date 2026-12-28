"""Retry, challenge detection, review-store backoff, and carry-over helpers.
    cd pipeline && .venv/bin/python -m tests.test_http_resilience
"""
import os
import sys
import unittest
from unittest.mock import Mock, patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from ona_pipeline import util  # noqa: E402
from ona_pipeline import review_store  # noqa: E402


def _resp(status, body=b"ok", headers=None, url="https://example.test/feed"):
    r = Mock()
    r.status_code = status
    r.content = body
    r.text = body.decode()
    r.headers = headers or {}
    r.url = url
    r.json = lambda: {"ok": True}

    def raise_for_status():
        if status >= 400:
            raise util.requests.HTTPError(f"HTTP {status}")

    r.raise_for_status = raise_for_status
    return r


class HttpResilienceTests(unittest.TestCase):
    def setUp(self):
        util._session = None
        util._robots.clear()
        util._last_hit.clear()
        util._browser_pref_hosts.clear()
        util._browser_skip_hosts.clear()

    def test_challenge_detects_cloudflare_html(self):
        r = _resp(403, b"<html><title>Just a moment...</title></html>")
        self.assertTrue(util._challenge(r))
        self.assertFalse(util._challenge(_resp(200, b"BEGIN:VCALENDAR")))

    def test_retry_after_header_is_honored(self):
        r = _resp(429, b"slow down", headers={"Retry-After": "7"})
        self.assertEqual(util._retry_wait(r, 0), 7.0)

    @patch("ona_pipeline.util.browser_get", side_effect=RuntimeError("no browser"))
    @patch("ona_pipeline.util._polite")
    @patch("ona_pipeline.util.session")
    def test_429_then_success(self, session, _polite, _browser):
        session.return_value.get.side_effect = [_resp(429, b"nope"), _resp(200, b"BEGIN:VCALENDAR")]
        with patch("ona_pipeline.util.time.sleep"):
            out = util.get("https://example.test/feed", retries=2)
        self.assertEqual(out.content, b"BEGIN:VCALENDAR")

    @patch("ona_pipeline.util.browser_get")
    @patch("ona_pipeline.util._polite")
    @patch("ona_pipeline.util.session")
    def test_403_uses_browser_fallback(self, session, _polite, browser_get):
        session.return_value.get.return_value = _resp(403, b"<title>Just a moment...</title>")
        browser_get.return_value = util.Fetched("https://parks.test/json", 200, b'{"events":[]}')
        with patch("ona_pipeline.util.time.sleep"):
            out = util.get("https://parks.test/json", retries=4)
        self.assertEqual(out.status_code, 200)
        self.assertEqual(out.json(), {"events": []})
        browser_get.assert_called()

    @patch("ona_pipeline.util.browser_get", side_effect=RuntimeError("blocked"))
    @patch("ona_pipeline.util._polite")
    @patch("ona_pipeline.util.session")
    def test_failed_fetch_raises_for_carry_over(self, session, _polite, _browser):
        session.return_value.get.return_value = _resp(403, b"forbidden")
        with patch("ona_pipeline.util.time.sleep"):
            with self.assertRaises(Exception):
                util.get("https://blocked.test/feed", retries=1)


class ReviewStoreRetryTests(unittest.TestCase):
    def test_ssl_error_retries_then_succeeds(self):
        ok = Mock(status_code=200)
        ok.json.return_value = [{"item_id": "x"}]
        with patch.dict(os.environ, {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_SERVICE_KEY": "k",
                                     "SUPABASE_ANON_KEY": "a"}):
            with patch("ona_pipeline.review_store.requests.request",
                       side_effect=[review_store.requests.exceptions.SSLError("eof"), ok]) as req:
                with patch("ona_pipeline.review_store.time.sleep"):
                    rows = review_store.latest()
        self.assertEqual(rows, [{"item_id": "x"}])
        self.assertEqual(req.call_count, 2)

    def test_paused_or_ssl_failure_is_unavailable(self):
        with patch.dict(os.environ, {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_SERVICE_KEY": "k",
                                     "SUPABASE_ANON_KEY": "a"}):
            with patch("ona_pipeline.review_store.requests.request",
                       side_effect=review_store.requests.exceptions.SSLError("eof")):
                with patch("ona_pipeline.review_store.time.sleep"):
                    with self.assertRaises(review_store.ReviewStoreUnavailable):
                        review_store.latest()

    def test_auth_error_is_not_retried_as_unavailable(self):
        denied = Mock(status_code=401)
        with patch.dict(os.environ, {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_SERVICE_KEY": "k",
                                     "SUPABASE_ANON_KEY": "a"}):
            with patch("ona_pipeline.review_store.requests.request", return_value=denied) as req:
                with self.assertRaises(review_store.ReviewStoreAuthError):
                    review_store.latest()
        self.assertEqual(req.call_count, 1)


if __name__ == "__main__":
    unittest.main()
