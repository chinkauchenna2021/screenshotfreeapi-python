"""
ScreenshotFreeAPI — Top-level client.

``ScreenshotFreeAPIClient`` is the main entry point for the SDK.  Instantiate it once
with your API key and access all resources as attributes.

Quick start::

    from screenshotfreeapi import ScreenshotFreeAPIClient

    client = ScreenshotFreeAPIClient(api_key="sfa_...")
    result = client.capture("https://stripe.com")
    print(result.screenshots[0].url)
"""

from typing import Any, Dict, Optional

from ._http import HttpClient
from .resources.auth import Auth
from .resources.billing import Billing
from .resources.integrations import Integrations
from .resources.jobs import Jobs
from .resources.monitors import Monitors
from .resources.screenshots import Screenshots
from .resources.workspaces import Workspaces
from .types import HealthResult, JobResult, ServiceStatus


class ScreenshotFreeAPIClient:
    """
    Synchronous client for the ScreenshotFreeAPI.

    Parameters
    ----------
    api_key:
        Your ScreenshotFreeAPI key (starts with ``sfa_``).
        Pass an empty string only for unauthenticated endpoints
        (``/billing/plans``, ``/health``).
    base_url:
        Override the default API root URL.  Useful for self-hosted
        deployments or testing against a local server.
    timeout:
        Socket read timeout in seconds (default 30).
    max_retries:
        Number of automatic retries on 429 / 5xx responses (default 3).

    Attributes
    ----------
    screenshots : Screenshots
        Enqueue and await web, mobile, and HTML screenshot jobs.
    jobs : Jobs
        Query job status and retrieve results.
    auth : Auth
        Register accounts and obtain management JWTs.
    billing : Billing
        Manage subscription plans, usage, and upgrades.
    workspaces : Workspaces
        Create and manage team workspaces.
    monitors : Monitors
        Schedule recurring app screenshot monitors.
    integrations : Integrations
        Manage Zapier REST hook subscriptions.

    Examples
    --------
    Basic screenshot::

        client = ScreenshotFreeAPIClient(api_key="sfa_...")
        result = client.capture("https://example.com")
        print(result.screenshots[0].url)

    With options::

        result = client.capture(
            "https://stripe.com/pricing",
            description="the pricing table",
            format="png",
            full_page=False,
        )

    Manual async pattern::

        job = client.screenshots.web({"url": "https://example.com"})
        print("Job enqueued:", job.job_id)

        result = client.screenshots.wait(job.job_id)
        print("Done:", result.screenshots[0].url)
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.screenshotfreeapi.com",
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError(
                "api_key is required.  "
                "Get yours at https://api.screenshotfreeapi.com/auth/register"
            )
        self._http = HttpClient(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
        )

        # Resource namespaces
        self.screenshots = Screenshots(self._http)
        self.jobs = Jobs(self._http)
        self.auth = Auth(self._http)
        self.billing = Billing(self._http)
        self.workspaces = Workspaces(self._http)
        self.monitors = Monitors(self._http)
        self.integrations = Integrations(self._http)

    # ------------------------------------------------------------------
    # Convenience methods
    # ------------------------------------------------------------------

    def capture(self, url: str, **kwargs: Any) -> JobResult:
        """
        Capture a web screenshot and return the result synchronously.

        This is the simplest way to take a screenshot — it enqueues a job,
        polls until it completes (up to 120 seconds), and returns the result.

        Parameters
        ----------
        url:
            The web page URL to capture.
        **kwargs:
            Any additional option accepted by :meth:`Screenshots.web`, e.g.:

            - ``description`` — AI targeting (plain English description)
            - ``element`` — CSS selector to crop to
            - ``format`` — ``"png"`` (default), ``"jpeg"``, ``"webp"``, or ``"pdf"``
            - ``full_page`` — capture the full scrollable page
            - ``dimensions`` — ``{"width": int, "height": int}``
            - ``block_ads`` — strip ads before capture
            - ``accept_cookies`` — auto-dismiss cookie banners

        Returns
        -------
        JobResult
            Completed job result with screenshot URLs.

        Raises
        ------
        JobFailedError
            If the screenshot job fails on the server.
        JobTimeoutError
            If the job does not complete within 120 seconds.

        Examples
        --------
        Basic capture::

            result = client.capture("https://stripe.com")
            print(result.screenshots[0].url)

        AI-targeted section::

            result = client.capture(
                "https://stripe.com/pricing",
                description="the pricing comparison table",
            )

        CSS selector crop::

            result = client.capture(
                "https://github.com",
                element=".hero-section",
                format="png",
            )
        """
        options: Dict[str, Any] = {"url": url}
        options.update(kwargs)
        return self.screenshots.web_and_wait(options)

    def health(self) -> HealthResult:
        """
        Check the health of the ScreenshotFreeAPI service.

        This endpoint is unauthenticated and returns the current status of
        all backing services (database, Redis, storage).

        Returns
        -------
        HealthResult
            Contains ``status``, ``version``, ``uptime``, and ``services``.
        """
        data = self._http.request("GET", "/health")
        return HealthResult(
            status=data.get("status", ""),
            version=data.get("version", ""),
            uptime=float(data.get("uptime", 0.0)),
            services=data.get("services"),
        )

    # ------------------------------------------------------------------
    # Repr
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        masked = (
            self._http.api_key[:8] + "..."
            if len(self._http.api_key) > 8
            else "***"
        )
        return (
            f"ScreenshotFreeAPIClient("
            f"api_key={masked!r}, "
            f"base_url={self._http.base_url!r})"
        )
