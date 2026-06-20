"""
Jobs resource — poll status and retrieve results for screenshot jobs.

Endpoints
---------
GET /jobs/{id}/status  → JobStatusResponse  (API key)
GET /jobs/{id}/result  → JobResult          (API key)
"""

from .._http import HttpClient
from ..types import JobResult, JobStatusResponse, ScreenshotItem


class Jobs:
    """Query existing screenshot jobs by ID."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def get_status(self, job_id: str) -> JobStatusResponse:
        """
        Poll the status of a screenshot job.

        Parameters
        ----------
        job_id:
            The ``jobId`` returned when the job was enqueued.

        Returns
        -------
        JobStatusResponse
            Contains ``status`` (``"queued"``, ``"processing"``,
            ``"completed"``, or ``"failed"``), ``progress`` (0–100),
            and optional ``error`` / timestamp fields.

        Raises
        ------
        NotFoundError
            If the job does not exist or belongs to a different API key.
        AuthenticationError
            If the API key is invalid.
        """
        data = self._http.request("GET", f"/jobs/{job_id}/status")
        return JobStatusResponse(
            job_id=data.get("jobId", job_id),
            status=data.get("status", ""),
            progress=data.get("progress", 0),
            error=data.get("error"),
            created_at=data.get("createdAt"),
            updated_at=data.get("updatedAt"),
            completed_at=data.get("completedAt"),
        )

    def get_result(self, job_id: str) -> JobResult:
        """
        Fetch the completed result for a screenshot job.

        This endpoint returns a meaningful response only when the job has
        reached ``"completed"`` status.  Call :meth:`get_status` first if
        you are not sure whether the job is done.

        Parameters
        ----------
        job_id:
            The ``jobId`` returned when the job was enqueued.

        Returns
        -------
        JobResult
            Contains the list of :class:`ScreenshotItem` objects (each with a
            pre-signed URL) and a ``metadata`` dict.

        Raises
        ------
        NotFoundError
            If the job does not exist or belongs to a different API key.
        AuthenticationError
            If the API key is invalid.
        """
        data = self._http.request("GET", f"/jobs/{job_id}/result")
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
