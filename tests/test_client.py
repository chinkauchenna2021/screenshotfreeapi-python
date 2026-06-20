"""
Unit tests for the ScreenshotFreeAPI Python SDK.

Run with::

    python -m pytest tests/
    # or
    python -m unittest discover tests/

Tests use only the Python stdlib (``unittest``, ``unittest.mock``) — no
third-party test framework is required.
"""

import json
import unittest
import urllib.error
from http.client import HTTPMessage
from unittest.mock import MagicMock, patch

from screenshotfreeapi import (
    AuthenticationError,
    JobFailedError,
    JobResult,
    JobTimeoutError,
    QuotaExceededError,
    RateLimitError,
    ScreenshotFreeAPIClient,
    ScreenshotFreeAPIError,
    ValidationError,
    verify_webhook_signature,
)
from screenshotfreeapi._http import HttpClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_http_error(status: int, body: dict, headers: dict = None) -> urllib.error.HTTPError:
    """Build a ``urllib.error.HTTPError`` for use in mocks."""
    raw = json.dumps(body).encode("utf-8")
    mock_resp = MagicMock()
    mock_resp.read.return_value = raw

    # Build an HTTPMessage-like headers object
    msg = HTTPMessage()
    for k, v in (headers or {}).items():
        msg[k] = v

    err = urllib.error.HTTPError(
        url="https://api.screenshotfreeapi.com/test",
        code=status,
        msg=body.get("message", "Error"),
        hdrs=msg,
        fp=mock_resp,
    )
    # urllib.error.HTTPError.read() delegates to fp.read()
    err.read = mock_resp.read
    return err


def _make_urlopen_return(body: dict, status: int = 200):
    """Build a context-manager mock for ``urllib.request.urlopen``."""
    raw = json.dumps(body).encode("utf-8")
    mock_resp = MagicMock()
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)
    mock_resp.status = status
    mock_resp.headers = HTTPMessage()
    mock_resp.read.return_value = raw
    return mock_resp


# ---------------------------------------------------------------------------
# Test: client initialisation
# ---------------------------------------------------------------------------


class TestClientInitialisation(unittest.TestCase):
    """ScreenshotFreeAPIClient construction and validation."""

    def test_raises_on_empty_api_key(self):
        """Passing an empty string as api_key must raise ValueError."""
        with self.assertRaises(ValueError) as ctx:
            ScreenshotFreeAPIClient(api_key="")
        self.assertIn("api_key is required", str(ctx.exception))

    def test_raises_on_whitespace_api_key(self):
        """A whitespace-only api_key is falsy and must raise ValueError."""
        with self.assertRaises(ValueError):
            ScreenshotFreeAPIClient(api_key="   ")

    def test_valid_construction(self):
        """A valid api_key should construct the client without errors."""
        client = ScreenshotFreeAPIClient(api_key="sfa_abc123")
        self.assertIsInstance(client, ScreenshotFreeAPIClient)
        self.assertIsNotNone(client.screenshots)
        self.assertIsNotNone(client.jobs)
        self.assertIsNotNone(client.auth)
        self.assertIsNotNone(client.billing)
        self.assertIsNotNone(client.workspaces)
        self.assertIsNotNone(client.monitors)
        self.assertIsNotNone(client.integrations)

    def test_custom_base_url(self):
        """base_url override should be stored on the internal HttpClient."""
        client = ScreenshotFreeAPIClient(
            api_key="sfa_abc123", base_url="http://localhost:3000"
        )
        self.assertEqual(client._http.base_url, "http://localhost:3000")

    def test_repr_masks_api_key(self):
        """repr() should not expose the full API key."""
        client = ScreenshotFreeAPIClient(api_key="sfa_supersecretkey999")
        r = repr(client)
        self.assertIn("sfa_sup", r)
        self.assertNotIn("sfa_supersecretkey999", r)


# ---------------------------------------------------------------------------
# Test: capture() delegates to screenshots.web_and_wait()
# ---------------------------------------------------------------------------


class TestCapture(unittest.TestCase):
    """client.capture() convenience method."""

    def test_capture_calls_web_and_wait(self):
        """
        ``capture(url, **kwargs)`` must delegate to
        ``screenshots.web_and_wait({"url": url, ...kwargs})``.
        """
        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        expected_result = JobResult(
            job_id="job_123",
            type="web",
            screenshots=[],
            metadata=None,
        )

        with patch.object(
            client.screenshots, "web_and_wait", return_value=expected_result
        ) as mock_wait:
            result = client.capture(
                "https://stripe.com", format="png", full_page=True
            )

        mock_wait.assert_called_once_with(
            {"url": "https://stripe.com", "format": "png", "full_page": True}
        )
        self.assertIs(result, expected_result)

    def test_capture_returns_job_result(self):
        """The return value of ``capture()`` must be a ``JobResult``."""
        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        fake = JobResult(job_id="x", type="web", screenshots=[], metadata={})
        with patch.object(client.screenshots, "web_and_wait", return_value=fake):
            result = client.capture("https://example.com")
        self.assertIsInstance(result, JobResult)


# ---------------------------------------------------------------------------
# Test: AuthenticationError on 401
# ---------------------------------------------------------------------------


class TestAuthenticationError(unittest.TestCase):
    """HTTP 401 → AuthenticationError."""

    @patch("urllib.request.urlopen")
    def test_401_raises_authentication_error(self, mock_urlopen):
        """A 401 response must raise ``AuthenticationError``."""
        mock_urlopen.side_effect = _make_http_error(
            401, {"message": "Invalid API key", "error": "Unauthorized"}
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_invalid")
        with self.assertRaises(AuthenticationError) as ctx:
            client.health()
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn("Invalid API key", ctx.exception.message)

    @patch("urllib.request.urlopen")
    def test_403_raises_forbidden_error(self, mock_urlopen):
        """A 403 response must raise ``ForbiddenError``."""
        from screenshotfreeapi import ForbiddenError

        mock_urlopen.side_effect = _make_http_error(
            403, {"message": "Account suspended", "error": "Forbidden"}
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_banned")
        with self.assertRaises(ForbiddenError) as ctx:
            client.health()
        self.assertEqual(ctx.exception.status_code, 403)

    @patch("urllib.request.urlopen")
    def test_authentication_error_is_screenshotfreeapi_error(self, mock_urlopen):
        """AuthenticationError must be a subclass of ScreenshotFreeAPIError."""
        mock_urlopen.side_effect = _make_http_error(
            401, {"message": "Unauthorized"}
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_x")
        with self.assertRaises(ScreenshotFreeAPIError):
            client.health()


# ---------------------------------------------------------------------------
# Test: RateLimitError on 429 with Retry-After header
# ---------------------------------------------------------------------------


class TestRateLimitError(unittest.TestCase):
    """HTTP 429 → RateLimitError or QuotaExceededError."""

    @patch("urllib.request.urlopen")
    def test_429_raises_rate_limit_error(self, mock_urlopen):
        """A plain 429 must raise ``RateLimitError``."""
        mock_urlopen.side_effect = _make_http_error(
            429,
            {"message": "Too many requests", "error": "RateLimitExceeded"},
            headers={"Retry-After": "30"},
        )
        http = HttpClient(api_key="sfa_test", max_retries=0)
        with self.assertRaises(RateLimitError) as ctx:
            http.request("GET", "/health")
        self.assertEqual(ctx.exception.retry_after, 30)
        self.assertEqual(ctx.exception.status_code, 429)

    @patch("urllib.request.urlopen")
    def test_429_quota_exceeded_raises_quota_error(self, mock_urlopen):
        """A 429 with ``error: QuotaExceeded`` must raise ``QuotaExceededError``."""
        mock_urlopen.side_effect = _make_http_error(
            429,
            {"message": "Quota exhausted", "error": "QuotaExceeded"},
            headers={"Retry-After": "3600"},
        )
        http = HttpClient(api_key="sfa_test", max_retries=0)
        with self.assertRaises(QuotaExceededError):
            http.request("GET", "/health")

    @patch("urllib.request.urlopen")
    def test_429_retry_after_default(self, mock_urlopen):
        """When Retry-After header is missing, ``retry_after`` defaults to 60."""
        mock_urlopen.side_effect = _make_http_error(
            429, {"message": "Rate limited"}
        )
        http = HttpClient(api_key="sfa_test", max_retries=0)
        with self.assertRaises(RateLimitError) as ctx:
            http.request("GET", "/health")
        self.assertEqual(ctx.exception.retry_after, 60)

    @patch("urllib.request.urlopen")
    def test_rate_limit_error_is_screenshotfreeapi_error(self, mock_urlopen):
        """RateLimitError must be a subclass of ScreenshotFreeAPIError."""
        mock_urlopen.side_effect = _make_http_error(
            429, {"message": "Rate limited"}
        )
        http = HttpClient(api_key="sfa_test", max_retries=0)
        with self.assertRaises(ScreenshotFreeAPIError):
            http.request("GET", "/health")


# ---------------------------------------------------------------------------
# Test: ValidationError on 400
# ---------------------------------------------------------------------------


class TestValidationError(unittest.TestCase):
    """HTTP 400 → ValidationError."""

    @patch("urllib.request.urlopen")
    def test_400_raises_validation_error(self, mock_urlopen):
        """A 400 must raise ``ValidationError`` with details."""
        mock_urlopen.side_effect = _make_http_error(
            400,
            {
                "message": "Validation failed",
                "error": "ValidationError",
                "details": [{"field": "url", "message": "url is required"}],
            },
        )
        http = HttpClient(api_key="sfa_test", max_retries=0)
        with self.assertRaises(ValidationError) as ctx:
            http.request("POST", "/screenshots/web", body={})
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIsNotNone(ctx.exception.details)


# ---------------------------------------------------------------------------
# Test: webhook signature verification
# ---------------------------------------------------------------------------


class TestWebhookSignature(unittest.TestCase):
    """verify_webhook_signature() correct behaviour."""

    def test_valid_signature_returns_true(self):
        """A correctly signed body must return True."""
        import hashlib
        import hmac as hmac_mod

        secret = "whsec_test_secret"
        raw_body = '{"jobId":"job_abc","status":"completed"}'
        expected_sig = hmac_mod.new(
            secret.encode("utf-8"),
            raw_body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        result = verify_webhook_signature(raw_body, expected_sig, secret)
        self.assertTrue(result)

    def test_invalid_signature_returns_false(self):
        """A tampered or wrong signature must return False."""
        result = verify_webhook_signature(
            '{"jobId":"job_abc"}',
            "deadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
            "correct_secret",
        )
        self.assertFalse(result)

    def test_wrong_secret_returns_false(self):
        """Using the wrong secret to verify must return False."""
        import hashlib
        import hmac as hmac_mod

        raw_body = '{"event":"screenshot.completed"}'
        # Sign with one secret
        sig = hmac_mod.new(
            b"right_secret",
            raw_body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # Verify with a different secret
        result = verify_webhook_signature(raw_body, sig, "wrong_secret")
        self.assertFalse(result)

    def test_empty_body_valid_signature(self):
        """Signing an empty body with a known secret should verify correctly."""
        import hashlib
        import hmac as hmac_mod

        secret = "s3cr3t"
        raw_body = ""
        sig = hmac_mod.new(
            secret.encode("utf-8"),
            raw_body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        self.assertTrue(verify_webhook_signature(raw_body, sig, secret))

    def test_modified_body_returns_false(self):
        """Modifying the body after signing must invalidate the signature."""
        import hashlib
        import hmac as hmac_mod

        secret = "my_secret"
        original = '{"amount":100}'
        sig = hmac_mod.new(
            secret.encode("utf-8"),
            original.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        tampered = '{"amount":9999}'
        self.assertFalse(verify_webhook_signature(tampered, sig, secret))


# ---------------------------------------------------------------------------
# Test: job polling / wait logic
# ---------------------------------------------------------------------------


class TestJobWait(unittest.TestCase):
    """Screenshots.wait() and the *_and_wait() convenience methods."""

    @patch("urllib.request.urlopen")
    def test_wait_polls_until_completed(self, mock_urlopen):
        """
        wait() should poll /status until ``completed`` then fetch /result.
        """
        # Sequence: queued → processing → completed → result
        status_queued = _make_urlopen_return(
            {"jobId": "j1", "status": "queued", "progress": 0}
        )
        status_processing = _make_urlopen_return(
            {"jobId": "j1", "status": "processing", "progress": 50}
        )
        status_completed = _make_urlopen_return(
            {"jobId": "j1", "status": "completed", "progress": 100}
        )
        result_data = _make_urlopen_return(
            {
                "jobId": "j1",
                "type": "web",
                "screenshots": [
                    {"url": "https://s3.example.com/img.png", "format": "png"}
                ],
                "metadata": {"processingMs": 3000},
            }
        )

        mock_urlopen.side_effect = [
            status_queued,
            status_processing,
            status_completed,
            result_data,
        ]

        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        result = client.screenshots.wait("j1", poll_interval_ms=0, timeout_ms=60000)

        self.assertIsInstance(result, JobResult)
        self.assertEqual(result.job_id, "j1")
        self.assertEqual(len(result.screenshots), 1)
        self.assertEqual(result.screenshots[0].url, "https://s3.example.com/img.png")

    @patch("urllib.request.urlopen")
    def test_wait_raises_job_failed_error(self, mock_urlopen):
        """wait() must raise JobFailedError when job status is 'failed'."""
        status_failed = _make_urlopen_return(
            {
                "jobId": "j2",
                "status": "failed",
                "progress": 0,
                "error": "Browser crashed",
            }
        )
        mock_urlopen.return_value = status_failed

        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        with self.assertRaises(JobFailedError) as ctx:
            client.screenshots.wait("j2", poll_interval_ms=0, timeout_ms=60000)
        self.assertEqual(ctx.exception.job_id, "j2")
        self.assertIn("Browser crashed", ctx.exception.reason)

    @patch("urllib.request.urlopen")
    def test_wait_raises_job_timeout_error(self, mock_urlopen):
        """wait() must raise JobTimeoutError when timeout_ms is exceeded."""
        # Always return 'processing' — never completes
        status_processing = _make_urlopen_return(
            {"jobId": "j3", "status": "processing", "progress": 30}
        )
        mock_urlopen.return_value = status_processing

        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        with self.assertRaises(JobTimeoutError) as ctx:
            # Very short timeout to keep the test fast
            client.screenshots.wait("j3", poll_interval_ms=0, timeout_ms=1)
        self.assertEqual(ctx.exception.job_id, "j3")
        self.assertEqual(ctx.exception.timeout_ms, 1)

    def test_on_progress_callback_is_called(self):
        """on_progress callback should be invoked for each poll cycle."""
        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        progress_values = []

        with patch("urllib.request.urlopen") as mock_urlopen:
            status_processing = _make_urlopen_return(
                {"jobId": "j4", "status": "processing", "progress": 42}
            )
            status_completed = _make_urlopen_return(
                {"jobId": "j4", "status": "completed", "progress": 100}
            )
            result_data = _make_urlopen_return(
                {
                    "jobId": "j4",
                    "type": "web",
                    "screenshots": [],
                    "metadata": {},
                }
            )
            mock_urlopen.side_effect = [
                status_processing,
                status_completed,
                result_data,
            ]

            client.screenshots.wait(
                "j4",
                poll_interval_ms=0,
                timeout_ms=60000,
                on_progress=progress_values.append,
            )

        self.assertIn(42, progress_values)
        self.assertIn(100, progress_values)


# ---------------------------------------------------------------------------
# Test: successful HTTP calls
# ---------------------------------------------------------------------------


class TestSuccessfulRequests(unittest.TestCase):
    """Verify that successful (2xx) responses are parsed correctly."""

    @patch("urllib.request.urlopen")
    def test_health_endpoint_parses_correctly(self, mock_urlopen):
        """GET /health should return a HealthResult with correct fields."""
        mock_urlopen.return_value = _make_urlopen_return(
            {
                "status": "ok",
                "version": "1.0.0",
                "uptime": 12345.6,
                "services": {"database": "ok", "redis": "ok"},
            }
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        result = client.health()
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.version, "1.0.0")
        self.assertAlmostEqual(result.uptime, 12345.6)
        self.assertEqual(result.services["database"], "ok")

    @patch("urllib.request.urlopen")
    def test_screenshots_web_parses_job_accepted(self, mock_urlopen):
        """POST /screenshots/web should return a JobAccepted with job_id."""
        mock_urlopen.return_value = _make_urlopen_return(
            {
                "jobId": "job_xyz",
                "status": "queued",
                "statusUrl": "/jobs/job_xyz/status",
                "estimatedSeconds": 8,
            },
            status=202,
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        accepted = client.screenshots.web({"url": "https://stripe.com"})
        self.assertEqual(accepted.job_id, "job_xyz")
        self.assertEqual(accepted.status, "queued")
        self.assertEqual(accepted.estimated_seconds, 8)

    @patch("urllib.request.urlopen")
    def test_auth_register_parses_result(self, mock_urlopen):
        """POST /auth/register should return a RegisterResult with api_key."""
        mock_urlopen.return_value = _make_urlopen_return(
            {
                "userId": "user_abc",
                "email": "test@example.com",
                "apiKey": "sfa_newkey123",
            }
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_any")
        result = client.auth.register("test@example.com", "password123!", "Test User")
        self.assertEqual(result.user_id, "user_abc")
        self.assertEqual(result.email, "test@example.com")
        self.assertEqual(result.api_key, "sfa_newkey123")

    @patch("urllib.request.urlopen")
    def test_jobs_get_result_parses_screenshots(self, mock_urlopen):
        """GET /jobs/{id}/result should return a JobResult with ScreenshotItems."""
        mock_urlopen.return_value = _make_urlopen_return(
            {
                "jobId": "job_abc",
                "type": "web",
                "screenshots": [
                    {
                        "url": "https://s3.example.com/img.png",
                        "format": "png",
                        "width": 1440,
                        "height": 900,
                        "capturedAt": "2026-06-08T10:00:00Z",
                        "selector": ".hero",
                    }
                ],
                "metadata": {
                    "processingMs": 4200,
                    "aiSelectorUsed": True,
                    "aiConfidence": 0.91,
                },
            }
        )
        client = ScreenshotFreeAPIClient(api_key="sfa_test")
        result = client.jobs.get_result("job_abc")
        self.assertEqual(result.job_id, "job_abc")
        self.assertEqual(result.type, "web")
        self.assertEqual(len(result.screenshots), 1)
        shot = result.screenshots[0]
        self.assertEqual(shot.url, "https://s3.example.com/img.png")
        self.assertEqual(shot.width, 1440)
        self.assertEqual(shot.height, 900)
        self.assertEqual(shot.selector, ".hero")


# ---------------------------------------------------------------------------
# Test: retry logic
# ---------------------------------------------------------------------------


class TestRetryLogic(unittest.TestCase):
    """HttpClient retries on 429 / 5xx and gives up after max_retries."""

    @patch("time.sleep")
    @patch("urllib.request.urlopen")
    def test_retries_on_500_then_succeeds(self, mock_urlopen, mock_sleep):
        """A 500 followed by a 200 should succeed after one retry."""
        fail = _make_http_error(500, {"message": "Internal Server Error"})
        success = _make_urlopen_return({"status": "ok", "version": "1", "uptime": 1.0, "services": {}})
        mock_urlopen.side_effect = [fail, success]

        http = HttpClient(api_key="sfa_test", max_retries=2, retry_delay=0.01)
        data = http.request("GET", "/health")
        self.assertEqual(data["status"], "ok")
        # sleep should have been called once for the first retry
        mock_sleep.assert_called()

    @patch("time.sleep")
    @patch("urllib.request.urlopen")
    def test_raises_after_max_retries_exhausted(self, mock_urlopen, mock_sleep):
        """If all retries are 500s the client must raise ScreenshotFreeAPIError."""
        fail = _make_http_error(500, {"message": "Server error"})
        mock_urlopen.side_effect = [fail, fail, fail, fail]  # more than max_retries

        http = HttpClient(api_key="sfa_test", max_retries=2, retry_delay=0.01)
        with self.assertRaises(ScreenshotFreeAPIError) as ctx:
            http.request("GET", "/health")
        self.assertGreaterEqual(ctx.exception.status_code, 500)

    @patch("time.sleep")
    @patch("urllib.request.urlopen")
    def test_does_not_retry_4xx(self, mock_urlopen, mock_sleep):
        """4xx errors (except 429) must not be retried."""
        fail = _make_http_error(404, {"message": "Not found"})
        mock_urlopen.side_effect = [fail]

        http = HttpClient(api_key="sfa_test", max_retries=3, retry_delay=0.01)
        with self.assertRaises(ScreenshotFreeAPIError):
            http.request("GET", "/jobs/nonexistent/status")

        # urlopen should only have been called once — no retries for 404
        self.assertEqual(mock_urlopen.call_count, 1)
        mock_sleep.assert_not_called()


# ---------------------------------------------------------------------------
# Test: camelCase conversion in screenshots resource
# ---------------------------------------------------------------------------


class TestCamelCaseConversion(unittest.TestCase):
    """_to_camel_dict() helper produces correct camelCase keys."""

    def test_snake_to_camel(self):
        from screenshotfreeapi.resources.screenshots import _to_camel_dict

        result = _to_camel_dict(
            {
                "url": "https://example.com",
                "full_page": True,
                "block_ads": False,
                "webhook_url": "https://hooks.example.com",
                "dimensions": {"width": 1280, "height": 800},
            }
        )
        self.assertEqual(result["url"], "https://example.com")
        self.assertIn("fullPage", result)
        self.assertIn("blockAds", result)
        self.assertIn("webhookUrl", result)
        self.assertIn("dimensions", result)
        self.assertEqual(result["dimensions"]["width"], 1280)

    def test_none_values_are_dropped(self):
        from screenshotfreeapi.resources.screenshots import _to_camel_dict

        result = _to_camel_dict({"url": "https://x.com", "element": None})
        self.assertNotIn("element", result)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
