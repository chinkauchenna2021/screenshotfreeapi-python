"""
Screenshots resource — enqueue and await screenshot jobs.

Endpoints
---------
POST /screenshots/web    → 202 JobAccepted  (API key)
POST /screenshots/mobile → 202 JobAccepted  (API key)
POST /screenshots/html   → 202 JobAccepted  (API key)
"""

import time
from typing import Any, Callable, Dict, Optional

from .._http import HttpClient
from ..errors import JobFailedError, JobTimeoutError
from ..types import JobAccepted, JobResult, ScreenshotItem

_POLL_INTERVAL_MS = 2000
_TIMEOUT_MS = 120_000


def _camel(key: str) -> str:
    """
    Convert a snake_case key to camelCase for the JSON payload.

    Simple implementation that handles single-underscore separations.
    """
    parts = key.split("_")
    return parts[0] + "".join(p.title() for p in parts[1:])


def _to_camel_dict(d: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively convert a snake_case dict to camelCase, dropping None values.
    """
    result: Dict[str, Any] = {}
    for k, v in d.items():
        if v is None:
            continue
        camel_key = _camel(k)
        if isinstance(v, dict):
            result[camel_key] = _to_camel_dict(v)
        else:
            result[camel_key] = v
    return result


def _parse_job_accepted(data: Dict[str, Any]) -> JobAccepted:
    return JobAccepted(
        job_id=data.get("jobId", ""),
        status=data.get("status", "queued"),
        status_url=data.get("statusUrl", ""),
        estimated_seconds=data.get("estimatedSeconds"),
    )


def _parse_job_result(job_id: str, data: Dict[str, Any]) -> JobResult:
    screenshots = [
        ScreenshotItem(
            url=s.get("url", ""),
            format=s.get("format", ""),
            width=s.get("width"),
            height=s.get("height"),
            captured_at=s.get("capturedAt"),
            selector=s.get("selector"),
        )
        for s in data.get("screenshots", [])
    ]
    return JobResult(
        job_id=data.get("jobId", job_id),
        type=data.get("type", ""),
        screenshots=screenshots,
        metadata=data.get("metadata"),
    )


class Screenshots:
    """
    Enqueue web, mobile, and HTML screenshot jobs and optionally wait for them.

    Typical usage::

        result = client.screenshots.web_and_wait({"url": "https://stripe.com"})
        print(result.screenshots[0].url)
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    # ------------------------------------------------------------------
    # Enqueue methods (return immediately with 202)
    # ------------------------------------------------------------------

    def web(self, options: Dict[str, Any]) -> JobAccepted:
        """
        Enqueue a web screenshot job.

        Parameters
        ----------
        options:
            Dict of screenshot parameters.  ``url`` is required.
            All keys should be snake_case (they are converted to camelCase
            before sending).

            Key options:

            - ``url`` *(required)*
            - ``description`` — plain-English description for AI targeting
            - ``element`` — CSS selector to crop to
            - ``dimensions`` — ``{"width": int, "height": int}``
            - ``full_page`` — capture the full scrollable page
            - ``format`` — ``"png"``, ``"jpeg"``, ``"webp"``, or ``"pdf"``
            - ``block_ads`` — strip ads before capture
            - ``accept_cookies`` — auto-dismiss cookie banners
            - ``stealth`` — enable stealth mode (BUSINESS plan)
            - ``proxy_location`` — geo-proxy region (BUSINESS plan)
            - ``video`` — ``{"duration": int, "fps": int}``
            - ``bypass_cache`` — ignore cached result
            - ``webhook_url`` — URL to notify on completion

        Returns
        -------
        JobAccepted
            Contains ``job_id``, ``status``, ``status_url``, and
            ``estimated_seconds``.
        """
        body = _to_camel_dict(options)
        data = self._http.request("POST", "/screenshots/web", body=body)
        return _parse_job_accepted(data)

    def mobile(self, options: Dict[str, Any]) -> JobAccepted:
        """
        Enqueue a mobile app screenshot job.

        Parameters
        ----------
        options:
            Dict of screenshot parameters.  Either ``app_name`` or
            ``bundle_id`` is required.

            Key options:

            - ``app_name`` — human-readable app name (e.g. ``"Instagram"``)
            - ``bundle_id`` — package name (e.g. ``"com.instagram.android"``)
            - ``platform`` — ``"ios"``, ``"android"``, or ``"both"``
            - ``include_store_listing`` — also capture App Store / Play Store
              listing page
            - ``device_emulation`` — Playwright device preset name
            - ``webhook_url`` — URL to notify on completion

        Returns
        -------
        JobAccepted
        """
        body = _to_camel_dict(options)
        data = self._http.request("POST", "/screenshots/mobile", body=body)
        return _parse_job_accepted(data)

    def html(self, options: Dict[str, Any]) -> JobAccepted:
        """
        Enqueue an HTML rendering job.

        Parameters
        ----------
        options:
            Dict of rendering parameters.  ``html`` is required.

            Key options:

            - ``html`` *(required)* — raw HTML string to render
            - ``dimensions`` — ``{"width": int, "height": int}``
            - ``full_page`` — capture full document height
            - ``format`` — ``"png"``, ``"jpeg"``, ``"webp"``, or ``"pdf"``
            - ``webhook_url`` — URL to notify on completion

        Returns
        -------
        JobAccepted
        """
        body = _to_camel_dict(options)
        data = self._http.request("POST", "/screenshots/html", body=body)
        return _parse_job_accepted(data)

    # ------------------------------------------------------------------
    # Fire-and-wait convenience methods
    # ------------------------------------------------------------------

    def web_and_wait(
        self,
        options: Dict[str, Any],
        poll_interval_ms: int = _POLL_INTERVAL_MS,
        timeout_ms: int = _TIMEOUT_MS,
        on_progress: Optional[Callable[[int], None]] = None,
    ) -> JobResult:
        """
        Enqueue a web screenshot job and block until it completes.

        Parameters
        ----------
        options:
            Same as :meth:`web`.
        poll_interval_ms:
            How often to poll for status, in milliseconds (default 2000).
        timeout_ms:
            Maximum total wait time in milliseconds (default 120 000).
        on_progress:
            Optional callback receiving the job progress integer (0–100)
            on each poll cycle.

        Returns
        -------
        JobResult
            The completed job result with screenshot URLs.

        Raises
        ------
        JobFailedError
            If the server reports the job as failed.
        JobTimeoutError
            If the job does not complete within ``timeout_ms``.
        """
        accepted = self.web(options)
        return self.wait(
            accepted.job_id,
            poll_interval_ms=poll_interval_ms,
            timeout_ms=timeout_ms,
            on_progress=on_progress,
        )

    def mobile_and_wait(
        self,
        options: Dict[str, Any],
        poll_interval_ms: int = _POLL_INTERVAL_MS,
        timeout_ms: int = _TIMEOUT_MS,
        on_progress: Optional[Callable[[int], None]] = None,
    ) -> JobResult:
        """
        Enqueue a mobile screenshot job and block until it completes.

        Parameters
        ----------
        options:
            Same as :meth:`mobile`.
        poll_interval_ms:
            Polling interval in milliseconds (default 2000).
        timeout_ms:
            Maximum wait time in milliseconds (default 120 000).
        on_progress:
            Optional progress callback.

        Returns
        -------
        JobResult
        """
        accepted = self.mobile(options)
        return self.wait(
            accepted.job_id,
            poll_interval_ms=poll_interval_ms,
            timeout_ms=timeout_ms,
            on_progress=on_progress,
        )

    def html_and_wait(
        self,
        options: Dict[str, Any],
        poll_interval_ms: int = _POLL_INTERVAL_MS,
        timeout_ms: int = _TIMEOUT_MS,
        on_progress: Optional[Callable[[int], None]] = None,
    ) -> JobResult:
        """
        Enqueue an HTML rendering job and block until it completes.

        Parameters
        ----------
        options:
            Same as :meth:`html`.
        poll_interval_ms:
            Polling interval in milliseconds (default 2000).
        timeout_ms:
            Maximum wait time in milliseconds (default 120 000).
        on_progress:
            Optional progress callback.

        Returns
        -------
        JobResult
        """
        accepted = self.html(options)
        return self.wait(
            accepted.job_id,
            poll_interval_ms=poll_interval_ms,
            timeout_ms=timeout_ms,
            on_progress=on_progress,
        )

    def wait(
        self,
        job_id: str,
        poll_interval_ms: int = _POLL_INTERVAL_MS,
        timeout_ms: int = _TIMEOUT_MS,
        on_progress: Optional[Callable[[int], None]] = None,
    ) -> JobResult:
        """
        Block until an already-enqueued job finishes and return its result.

        Parameters
        ----------
        job_id:
            ID of the job to wait for.
        poll_interval_ms:
            How often to call ``GET /jobs/{id}/status``, in milliseconds.
        timeout_ms:
            Maximum total wait time in milliseconds.
        on_progress:
            Optional callback called with the ``progress`` integer (0–100)
            on each poll.

        Returns
        -------
        JobResult

        Raises
        ------
        JobFailedError
            If the job reaches ``"failed"`` status.
        JobTimeoutError
            If the job has not completed within ``timeout_ms``.
        """
        deadline = time.monotonic() + timeout_ms / 1000.0
        interval = poll_interval_ms / 1000.0

        while True:
            status_resp = self._http.request("GET", f"/jobs/{job_id}/status")
            status = status_resp.get("status", "")
            progress = status_resp.get("progress", 0)

            if on_progress is not None:
                on_progress(progress)

            if status == "completed":
                result_data = self._http.request("GET", f"/jobs/{job_id}/result")
                return _parse_job_result(job_id, result_data)

            if status == "failed":
                raise JobFailedError(
                    job_id=job_id,
                    reason=status_resp.get("error") or "Job failed on the server.",
                )

            if time.monotonic() >= deadline:
                raise JobTimeoutError(job_id=job_id, timeout_ms=timeout_ms)

            # Sleep, but respect the deadline
            remaining = deadline - time.monotonic()
            sleep_for = min(interval, max(remaining, 0))
            if sleep_for > 0:
                time.sleep(sleep_for)
