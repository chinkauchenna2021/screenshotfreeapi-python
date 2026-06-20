"""
ScreenshotFreeAPI — Exception hierarchy.

Every error the SDK raises is a subclass of ScreenshotFreeAPIError (or one of the
two job-lifecycle exceptions that are not HTTP-related).
"""

from typing import Any, Dict, Optional


class ScreenshotFreeAPIError(Exception):
    """Base exception for all ScreenshotFreeAPI HTTP errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        error: Optional[str] = None,
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error = error
        self.details = details

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"status_code={self.status_code!r}, "
            f"error={self.error!r}, "
            f"message={self.message!r})"
        )


class AuthenticationError(ScreenshotFreeAPIError):
    """Raised when the server returns HTTP 401 — invalid or missing API key / JWT."""

    def __init__(
        self,
        message: str = "Authentication failed: invalid or missing credentials.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=401, **kwargs)


class ForbiddenError(ScreenshotFreeAPIError):
    """Raised when the server returns HTTP 403 — key revoked or account suspended."""

    def __init__(
        self,
        message: str = "Forbidden: API key revoked or account suspended.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=403, **kwargs)


class NotFoundError(ScreenshotFreeAPIError):
    """Raised when the server returns HTTP 404 — resource not found or not owned."""

    def __init__(
        self,
        message: str = "Resource not found.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=404, **kwargs)


class ValidationError(ScreenshotFreeAPIError):
    """Raised when the server returns HTTP 400 — request body failed validation."""

    def __init__(
        self,
        message: str = "Request validation failed.",
        details: Optional[Any] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=400, details=details, **kwargs)


class RateLimitError(ScreenshotFreeAPIError):
    """
    Raised when the server returns HTTP 429 due to per-minute rate limiting.

    ``retry_after`` is the number of seconds to wait before retrying (parsed
    from the ``Retry-After`` response header, defaulting to 60 if absent).
    """

    def __init__(
        self,
        message: str = "Rate limit exceeded.",
        retry_after: int = 60,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=429, **kwargs)
        self.retry_after = retry_after


class QuotaExceededError(ScreenshotFreeAPIError):
    """
    Raised when the server returns HTTP 429 with ``error: "QuotaExceeded"`` —
    the account's monthly screenshot quota has been exhausted.
    """

    def __init__(
        self,
        message: str = "Monthly screenshot quota exceeded.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=429, **kwargs)


class PaymentRequiredError(ScreenshotFreeAPIError):
    """Raised when the server returns HTTP 402 — subscription cancelled or payment overdue."""

    def __init__(
        self,
        message: str = "Payment required: subscription cancelled or payment overdue.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, status_code=402, **kwargs)


# ---------------------------------------------------------------------------
# Job-lifecycle errors (not HTTP errors)
# ---------------------------------------------------------------------------


class JobFailedError(Exception):
    """Raised by ``wait_for_job`` / ``*_and_wait`` when a job reaches FAILED status."""

    def __init__(self, job_id: str, reason: str = "Job failed on the server.") -> None:
        super().__init__(f"Job {job_id!r} failed: {reason}")
        self.job_id = job_id
        self.reason = reason

    def __repr__(self) -> str:
        return f"JobFailedError(job_id={self.job_id!r}, reason={self.reason!r})"


class JobTimeoutError(Exception):
    """Raised by ``wait_for_job`` / ``*_and_wait`` when polling exceeds ``timeout_ms``."""

    def __init__(self, job_id: str, timeout_ms: int) -> None:
        super().__init__(
            f"Job {job_id!r} did not complete within {timeout_ms} ms."
        )
        self.job_id = job_id
        self.timeout_ms = timeout_ms

    def __repr__(self) -> str:
        return (
            f"JobTimeoutError(job_id={self.job_id!r}, timeout_ms={self.timeout_ms!r})"
        )
