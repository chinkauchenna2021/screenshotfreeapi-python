"""
ScreenshotFreeAPI — HTTP transport layer.

Uses only Python stdlib (``urllib.request``, ``json``, ``time``).
Zero third-party dependencies.

Retry policy
------------
- Retry on HTTP 429 and 5xx.
- Do **not** retry 4xx (except 429).
- Maximum ``max_retries`` attempts (default 3).
- Exponential back-off starting at ``retry_delay`` seconds (default 1 s).
- On 429 with a ``Retry-After`` header, honour that value instead.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from .errors import (
    AuthenticationError,
    ForbiddenError,
    NotFoundError,
    PaymentRequiredError,
    QuotaExceededError,
    RateLimitError,
    ScreenshotFreeAPIError,
    ValidationError,
)

_DEFAULT_BASE_URL = "https://api.screenshotfreeapi.com"
_DEFAULT_TIMEOUT = 30
_DEFAULT_MAX_RETRIES = 3
_DEFAULT_RETRY_DELAY = 1.0


class HttpClient:
    """
    Minimal synchronous HTTP client for the ScreenshotFreeAPI.

    Parameters
    ----------
    api_key:
        Your ScreenshotFreeAPI key (``sfa_…``).  Used as the default
        ``Authorization: Bearer`` header on every request.
    base_url:
        Root URL of the API (default ``https://api.screenshotfreeapi.com``).
    timeout:
        Socket timeout in seconds (default 30).
    max_retries:
        How many times to retry on 429 / 5xx before giving up (default 3).
    retry_delay:
        Initial back-off delay in seconds; doubled on each retry (default 1 s).
    user_agent:
        Value sent as the ``User-Agent`` header.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: int = _DEFAULT_TIMEOUT,
        max_retries: int = _DEFAULT_MAX_RETRIES,
        retry_delay: float = _DEFAULT_RETRY_DELAY,
        user_agent: str = "screenshotfreeapi-python/1.0.0",
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.user_agent = user_agent

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        query: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        """
        Execute an HTTP request and return the parsed JSON body.

        Parameters
        ----------
        method:
            HTTP verb in upper-case, e.g. ``"GET"``, ``"POST"``.
        path:
            API path starting with ``/``, e.g. ``"/health"``.
        body:
            Optional dict to JSON-encode as the request body.
        query:
            Optional dict of query-string parameters.
        headers:
            Optional dict of *extra* headers.  Use this to pass a JWT
            ``Authorization`` header for billing / workspace / monitor
            endpoints that require a management token instead of an API key.

        Returns
        -------
        Any
            The parsed JSON response (dict, list, or primitive).

        Raises
        ------
        ScreenshotFreeAPIError (or a subclass)
            On any non-2xx HTTP response.
        """
        url = self._build_url(path, query)
        attempt = 0
        delay = self.retry_delay

        while True:
            attempt += 1
            try:
                response_data, status_code, response_headers = self._do_request(
                    method, url, body, headers
                )
            except urllib.error.HTTPError as exc:
                status_code = exc.code
                # exc.headers may be an http.client.HTTPMessage; convert safely
                try:
                    response_headers = {k: v for k, v in exc.headers.items()} if exc.headers else {}
                except Exception:
                    response_headers = {}
                try:
                    raw = exc.read()
                    response_data = json.loads(raw.decode("utf-8"))
                except Exception:
                    response_data = {}

                should_retry = self._should_retry(status_code, attempt)
                if should_retry:
                    wait = self._retry_wait(status_code, response_headers, delay)
                    time.sleep(wait)
                    delay *= 2
                    continue

                self._raise_for_status(status_code, response_data, response_headers)
                return response_data  # unreachable, but keeps type checkers happy

            except urllib.error.URLError as exc:
                # Network-level error — treat as transient and retry
                if attempt <= self.max_retries:
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise ScreenshotFreeAPIError(
                    f"Network error: {exc.reason}", status_code=0
                ) from exc

            # Success path
            return response_data

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_url(
        self, path: str, query: Optional[Dict[str, Any]]
    ) -> str:
        url = self.base_url + path
        if query:
            filtered = {k: v for k, v in query.items() if v is not None}
            if filtered:
                url = url + "?" + urllib.parse.urlencode(filtered)
        return url

    def _build_headers(
        self, extra: Optional[Dict[str, str]] = None
    ) -> Dict[str, str]:
        h: Dict[str, str] = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        if extra:
            # Allow callers to override Authorization (e.g. with a JWT)
            h.update(extra)
        return h

    def _do_request(
        self,
        method: str,
        url: str,
        body: Optional[Dict[str, Any]],
        extra_headers: Optional[Dict[str, str]],
    ):
        """
        Perform the actual HTTP call.

        Returns ``(response_data, status_code, response_headers)``.
        Raises ``urllib.error.HTTPError`` on non-2xx; ``urllib.error.URLError``
        on network errors.
        """
        headers = self._build_headers(extra_headers)
        data: Optional[bytes] = None

        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(
            url, data=data, headers=headers, method=method
        )

        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            status_code: int = resp.status
            response_headers: Dict[str, str] = dict(resp.headers)
            raw = resp.read()

        if raw:
            try:
                response_data = json.loads(raw.decode("utf-8"))
            except ValueError:
                response_data = {"_raw": raw.decode("utf-8", errors="replace")}
        else:
            response_data = {}

        return response_data, status_code, response_headers

    def _should_retry(self, status_code: int, attempt: int) -> bool:
        """Return True if the request should be retried."""
        if attempt > self.max_retries:
            return False
        return status_code == 429 or status_code >= 500

    def _retry_wait(
        self,
        status_code: int,
        headers: Dict[str, str],
        default_delay: float,
    ) -> float:
        """Return how long (seconds) to wait before the next retry."""
        if status_code == 429:
            # Honour Retry-After header with case-insensitive lookup
            lower_headers = {k.lower(): v for k, v in headers.items()}
            header_val = lower_headers.get("retry-after")
            if header_val:
                try:
                    return float(header_val)
                except ValueError:
                    pass
        return default_delay

    def _raise_for_status(
        self,
        status_code: int,
        data: Any,
        headers: Dict[str, str],
    ) -> None:
        """Map an HTTP error status to the appropriate SDK exception."""
        if isinstance(data, dict):
            msg = data.get("message") or data.get("error") or "Unknown error"
            error_code = data.get("error")
            details = data.get("details")
        else:
            msg = str(data) if data else "Unknown error"
            error_code = None
            details = None

        if status_code == 400:
            raise ValidationError(message=msg, details=details, error=error_code)

        if status_code == 401:
            raise AuthenticationError(message=msg, error=error_code)

        if status_code == 402:
            raise PaymentRequiredError(message=msg, error=error_code)

        if status_code == 403:
            raise ForbiddenError(message=msg, error=error_code)

        if status_code == 404:
            raise NotFoundError(message=msg, error=error_code)

        if status_code == 429:
            if error_code == "QuotaExceeded" or (
                isinstance(data, dict) and data.get("error") == "QuotaExceeded"
            ):
                raise QuotaExceededError(message=msg, error=error_code)

            lower_headers = {k.lower(): v for k, v in headers.items()}
            header_val = lower_headers.get("retry-after")
            retry_after = 60
            if header_val:
                try:
                    retry_after = int(float(header_val))
                except ValueError:
                    pass
            raise RateLimitError(message=msg, retry_after=retry_after, error=error_code)

        # 5xx or anything else
        raise ScreenshotFreeAPIError(message=msg, status_code=status_code, error=error_code)
