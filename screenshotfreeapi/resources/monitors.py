"""
Monitors resource — schedule recurring app captures.

All endpoints require a management JWT obtained via ``POST /auth/token``.

Endpoints
---------
POST   /monitors/app              → Monitor            (JWT)
GET    /monitors/app              → List[Monitor]      (JWT)
GET    /monitors/app/{id}         → Monitor            (JWT)
DELETE /monitors/app/{id}         → { message }        (JWT)
GET    /monitors/app/{id}/history → List[MonitorRun]   (JWT)
"""

from typing import Any, Dict, List

from .._http import HttpClient
from ..types import Monitor, MonitorRun


class Monitors:
    """Create and manage scheduled app screenshot monitors."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _jwt_headers(self, jwt: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {jwt}"}

    def _parse_monitor(self, data: Dict[str, Any]) -> Monitor:
        return Monitor(
            id=data.get("id", ""),
            app_name=data.get("appName"),
            bundle_id=data.get("bundleId"),
            platform=data.get("platform"),
            schedule=data.get("schedule"),
            webhook_url=data.get("webhookUrl"),
            notify_on_update=data.get("notifyOnUpdate"),
            created_at=data.get("createdAt"),
            last_run_at=data.get("lastRunAt"),
            status=data.get("status"),
        )

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def create(self, jwt: str, options: Dict[str, Any]) -> Monitor:
        """
        Create a new app monitor.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        options:
            Monitor configuration dict.  Accepted keys (snake_case):

            - ``app_name`` — human-readable app name
            - ``bundle_id`` — package / bundle identifier
            - ``platform`` — ``"ios"``, ``"android"``, or ``"both"``
            - ``schedule`` — cron expression (e.g. ``"0 9 * * *"``)
            - ``webhook_url`` — URL to POST run results to
            - ``notify_on_update`` — send webhook only when app version changes

        Returns
        -------
        Monitor
        """
        # Convert snake_case option keys to camelCase
        from .screenshots import _to_camel_dict
        body = _to_camel_dict(options)
        data = self._http.request(
            "POST",
            "/monitors/app",
            body=body,
            headers=self._jwt_headers(jwt),
        )
        return self._parse_monitor(data)

    def list(self, jwt: str) -> List[Monitor]:
        """
        List all monitors owned by the authenticated user.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.

        Returns
        -------
        List[Monitor]
        """
        data = self._http.request(
            "GET", "/monitors/app", headers=self._jwt_headers(jwt)
        )
        rows = data if isinstance(data, list) else data.get("monitors", [])
        return [self._parse_monitor(m) for m in rows]

    def get(self, jwt: str, monitor_id: str) -> Monitor:
        """
        Fetch a single monitor by ID.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        monitor_id:
            Monitor ID.

        Returns
        -------
        Monitor
        """
        data = self._http.request(
            "GET",
            f"/monitors/app/{monitor_id}",
            headers=self._jwt_headers(jwt),
        )
        return self._parse_monitor(data)

    def delete(self, jwt: str, monitor_id: str) -> Dict[str, Any]:
        """
        Delete a monitor.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        monitor_id:
            Monitor ID to delete.

        Returns
        -------
        dict
            Server acknowledgement.
        """
        return self._http.request(
            "DELETE",
            f"/monitors/app/{monitor_id}",
            headers=self._jwt_headers(jwt),
        )

    def get_history(
        self, jwt: str, monitor_id: str, limit: int = 30
    ) -> List[MonitorRun]:
        """
        Fetch run history for a monitor.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        monitor_id:
            Monitor ID.
        limit:
            Maximum number of run records to return (default 30).

        Returns
        -------
        List[MonitorRun]
            Ordered by run time descending (most recent first).
        """
        data = self._http.request(
            "GET",
            f"/monitors/app/{monitor_id}/history",
            query={"limit": limit},
            headers=self._jwt_headers(jwt),
        )
        rows = data if isinstance(data, list) else data.get("history", [])
        result: List[MonitorRun] = []
        for row in rows:
            result.append(
                MonitorRun(
                    id=row.get("id", ""),
                    monitor_id=row.get("monitorId", monitor_id),
                    run_at=row.get("runAt", ""),
                    status=row.get("status", ""),
                    screenshot_url=row.get("screenshotUrl"),
                    diff_url=row.get("diffUrl"),
                    version_detected=row.get("versionDetected"),
                    changed=row.get("changed"),
                    error=row.get("error"),
                )
            )
        return result
