"""
ScreenshotFreeAPI — Request/response dataclasses.

All dataclasses use Python 3.8-compatible type annotations
(``Optional[X]`` instead of ``X | None``, ``List[X]`` instead of ``list[X]``).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Shared primitives
# ---------------------------------------------------------------------------


@dataclass
class Dimensions:
    """Viewport / output dimensions for a web screenshot."""

    width: int
    height: int


@dataclass
class CustomStorage:
    """Bring-your-own S3 bucket configuration (BUSINESS plan+)."""

    bucket: str
    region: str
    access_key_id: str
    secret_access_key: str
    endpoint: Optional[str] = None


@dataclass
class VideoOptions:
    """Parameters for the video-capture mode (GROWTH plan+)."""

    duration: int  # seconds
    fps: int = 30


# ---------------------------------------------------------------------------
# Screenshot request option bags
# ---------------------------------------------------------------------------


@dataclass
class WebScreenshotOptions:
    """
    Full set of options accepted by ``POST /screenshots/web``.

    Only ``url`` is required; all other fields are optional.
    """

    url: str
    description: Optional[str] = None
    element: Optional[str] = None
    dimensions: Optional[Dimensions] = None
    full_page: Optional[bool] = None
    scrolling: Optional[bool] = None
    format: Optional[str] = None          # "png" | "jpeg" | "webp" | "pdf"
    paper_size: Optional[str] = None      # "A4" | "Letter" etc. (PDF only)
    block_ads: Optional[bool] = None
    accept_cookies: Optional[bool] = None
    stealth: Optional[bool] = None
    proxy_location: Optional[str] = None
    video: Optional[VideoOptions] = None
    bypass_cache: Optional[bool] = None
    storage: Optional[CustomStorage] = None
    webhook_url: Optional[str] = None


@dataclass
class MobileScreenshotOptions:
    """
    Full set of options accepted by ``POST /screenshots/mobile``.

    Either ``app_name`` or ``bundle_id`` is required.
    """

    app_name: Optional[str] = None
    bundle_id: Optional[str] = None
    platform: Optional[str] = None          # "ios" | "android" | "both"
    include_store_listing: Optional[bool] = None
    device_emulation: Optional[str] = None  # Playwright device name
    webhook_url: Optional[str] = None


@dataclass
class HtmlScreenshotOptions:
    """
    Full set of options accepted by ``POST /screenshots/html``.

    ``html`` is required.
    """

    html: str
    dimensions: Optional[Dimensions] = None
    full_page: Optional[bool] = None
    format: Optional[str] = None    # "png" | "jpeg" | "webp" | "pdf"
    webhook_url: Optional[str] = None


# ---------------------------------------------------------------------------
# Job lifecycle responses
# ---------------------------------------------------------------------------


@dataclass
class JobAccepted:
    """202 response returned when a screenshot job is successfully enqueued."""

    job_id: str
    status: str
    status_url: str
    estimated_seconds: Optional[int] = None


@dataclass
class JobStatusResponse:
    """Response from ``GET /jobs/{id}/status``."""

    job_id: str
    status: str   # "queued" | "processing" | "completed" | "failed"
    progress: int = 0
    error: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None


@dataclass
class ScreenshotItem:
    """A single captured screenshot/PDF/video within a job result."""

    url: str
    format: str
    width: Optional[int] = None
    height: Optional[int] = None
    captured_at: Optional[str] = None
    selector: Optional[str] = None


@dataclass
class WebJobMetadata:
    """Metadata block returned inside a web-job result."""

    processing_ms: Optional[int] = None
    page_title: Optional[str] = None
    ai_selector_used: Optional[bool] = None
    raw_ai_selector: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_model: Optional[str] = None
    ai_selector_failed: Optional[bool] = None
    ai_fallback_used: Optional[bool] = None


@dataclass
class MobileJobMetadata:
    """Metadata block returned inside a mobile-job result."""

    processing_ms: Optional[int] = None
    app_name: Optional[str] = None
    platform: Optional[str] = None
    store: Optional[str] = None
    version: Optional[str] = None
    rating: Optional[float] = None
    reviews: Optional[int] = None


@dataclass
class JobResult:
    """Full response from ``GET /jobs/{id}/result`` (when completed)."""

    job_id: str
    type: str   # "web" | "mobile" | "html"
    screenshots: List[ScreenshotItem] = field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


@dataclass
class RegisterResult:
    """Response from ``POST /auth/register``."""

    user_id: str
    email: str
    api_key: str


@dataclass
class TokenResult:
    """Response from ``POST /auth/token`` and ``POST /auth/refresh``."""

    token: str
    expires_at: str
    refresh_token: Optional[str] = None


# ---------------------------------------------------------------------------
# Billing
# ---------------------------------------------------------------------------


@dataclass
class PlanInfo:
    """A single plan tier as returned by ``GET /billing/plans``."""

    id: str
    name: str
    price_monthly: float
    screenshots_per_month: int
    requests_per_minute: int
    features: List[str] = field(default_factory=list)


@dataclass
class SubscriptionInfo:
    """Current subscription returned by ``GET /billing/plan``."""

    plan: str
    status: str
    screenshots_used: int
    screenshots_limit: int
    resets_at: Optional[str] = None
    started_at: Optional[str] = None
    next_billing_date: Optional[str] = None


@dataclass
class UsageDay:
    """One day's usage record from ``GET /billing/usage``."""

    date: str
    screenshots: int
    requests: int


@dataclass
class UpgradeResult:
    """Response from ``POST /billing/upgrade``."""

    payment_link: Optional[str] = None
    message: Optional[str] = None
    tx_ref: Optional[str] = None


@dataclass
class VerifyPaymentResult:
    """Response from ``GET /billing/verify``."""

    status: str
    plan: Optional[str] = None
    message: Optional[str] = None


# ---------------------------------------------------------------------------
# Workspaces
# ---------------------------------------------------------------------------


@dataclass
class WorkspaceMember:
    """A single member entry inside a Workspace."""

    user_id: str
    email: str
    role: str   # "owner" | "admin" | "member"
    joined_at: Optional[str] = None


@dataclass
class Workspace:
    """A team workspace returned by workspace endpoints."""

    id: str
    name: str
    owner_id: str
    created_at: Optional[str] = None
    members: List[WorkspaceMember] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Monitors
# ---------------------------------------------------------------------------


@dataclass
class CreateMonitorOptions:
    """Options for creating an app monitor via ``POST /monitors/app``."""

    app_name: Optional[str] = None
    bundle_id: Optional[str] = None
    platform: Optional[str] = None   # "ios" | "android" | "both"
    schedule: Optional[str] = None   # cron expression, e.g. "0 9 * * *"
    webhook_url: Optional[str] = None
    notify_on_update: Optional[bool] = None


@dataclass
class Monitor:
    """An app monitor record."""

    id: str
    app_name: Optional[str] = None
    bundle_id: Optional[str] = None
    platform: Optional[str] = None
    schedule: Optional[str] = None
    webhook_url: Optional[str] = None
    notify_on_update: Optional[bool] = None
    created_at: Optional[str] = None
    last_run_at: Optional[str] = None
    status: Optional[str] = None


@dataclass
class MonitorRun:
    """A single historical run record from ``GET /monitors/app/{id}/history``."""

    id: str
    monitor_id: str
    run_at: str
    status: str
    screenshot_url: Optional[str] = None
    diff_url: Optional[str] = None
    version_detected: Optional[str] = None
    changed: Optional[bool] = None
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Integrations
# ---------------------------------------------------------------------------


@dataclass
class ZapierSubscription:
    """A Zapier REST hook subscription."""

    id: str
    event: str
    target_url: str
    created_at: Optional[str] = None


# ---------------------------------------------------------------------------
# System
# ---------------------------------------------------------------------------


@dataclass
class ServiceStatus:
    """Status of an individual backing service."""

    status: str
    latency_ms: Optional[int] = None


@dataclass
class HealthResult:
    """Response from ``GET /health``."""

    status: str
    version: str
    uptime: float
    services: Optional[Dict[str, Any]] = None
