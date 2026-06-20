"""
screenshotfreeapi — Official Python SDK for the ScreenshotFreeAPI.

Quick start::

    from screenshotfreeapi import ScreenshotFreeAPIClient

    client = ScreenshotFreeAPIClient(api_key="sfa_...")
    result = client.capture("https://stripe.com")
    print(result.screenshots[0].url)

All public names are re-exported from this module so users only ever need::

    from screenshotfreeapi import ScreenshotFreeAPIClient, RateLimitError, JobResult
"""

from .client import ScreenshotFreeAPIClient
from .errors import (
    AuthenticationError,
    ForbiddenError,
    JobFailedError,
    JobTimeoutError,
    NotFoundError,
    PaymentRequiredError,
    QuotaExceededError,
    RateLimitError,
    ScreenshotFreeAPIError,
    ValidationError,
)
from .resources.auth import Auth
from .resources.billing import Billing
from .resources.integrations import Integrations
from .resources.jobs import Jobs
from .resources.monitors import Monitors
from .resources.screenshots import Screenshots
from .resources.workspaces import Workspaces
from .types import (
    CreateMonitorOptions,
    CustomStorage,
    Dimensions,
    HealthResult,
    HtmlScreenshotOptions,
    JobAccepted,
    JobResult,
    JobStatusResponse,
    MobileJobMetadata,
    MobileScreenshotOptions,
    Monitor,
    MonitorRun,
    PlanInfo,
    RegisterResult,
    ScreenshotItem,
    ServiceStatus,
    SubscriptionInfo,
    TokenResult,
    UpgradeResult,
    UsageDay,
    VerifyPaymentResult,
    VideoOptions,
    WebJobMetadata,
    WebScreenshotOptions,
    Workspace,
    WorkspaceMember,
    ZapierSubscription,
)
from .webhooks import verify_webhook_signature

__version__ = "1.0.0"

__all__ = [
    # Version
    "__version__",
    # Main client
    "ScreenshotFreeAPIClient",
    # Resource classes
    "Auth",
    "Billing",
    "Integrations",
    "Jobs",
    "Monitors",
    "Screenshots",
    "Workspaces",
    # Errors
    "ScreenshotFreeAPIError",
    "AuthenticationError",
    "ForbiddenError",
    "NotFoundError",
    "ValidationError",
    "RateLimitError",
    "QuotaExceededError",
    "PaymentRequiredError",
    "JobFailedError",
    "JobTimeoutError",
    # Request option types
    "WebScreenshotOptions",
    "MobileScreenshotOptions",
    "HtmlScreenshotOptions",
    "Dimensions",
    "CustomStorage",
    "VideoOptions",
    "CreateMonitorOptions",
    # Response types
    "JobAccepted",
    "JobStatusResponse",
    "JobResult",
    "ScreenshotItem",
    "WebJobMetadata",
    "MobileJobMetadata",
    "RegisterResult",
    "TokenResult",
    "PlanInfo",
    "SubscriptionInfo",
    "UsageDay",
    "UpgradeResult",
    "VerifyPaymentResult",
    "Workspace",
    "WorkspaceMember",
    "Monitor",
    "MonitorRun",
    "ZapierSubscription",
    "HealthResult",
    "ServiceStatus",
    # Utilities
    "verify_webhook_signature",
]
