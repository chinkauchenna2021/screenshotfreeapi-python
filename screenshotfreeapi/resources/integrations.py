"""
Integrations resource — Zapier REST hook management.

All endpoints use standard API key auth (not JWT).

Endpoints
---------
POST   /integrations/zapier/subscribe           → ZapierSubscription  (API key)
DELETE /integrations/zapier/unsubscribe/{id}    → { message }         (API key)
GET    /integrations/zapier/triggers/{event}    → list                (API key)
"""

from typing import Any, Dict, List

from .._http import HttpClient
from ..types import ZapierSubscription


class Integrations:
    """Manage third-party integrations (Zapier REST hooks)."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def zapier_subscribe(self, event: str, target_url: str) -> ZapierSubscription:
        """
        Register a Zapier REST hook subscription.

        Zapier calls this automatically when a user enables a Zap.
        You can also call it directly to register a webhook for any supported
        event.

        Parameters
        ----------
        event:
            Event name to subscribe to.  Examples:

            - ``"screenshot.completed"``
            - ``"screenshot.failed"``
            - ``"monitor.updated"``

        target_url:
            The webhook URL that Zapier (or your system) will listen on.

        Returns
        -------
        ZapierSubscription
            Contains ``id``, ``event``, ``target_url``, and ``created_at``.
        """
        data = self._http.request(
            "POST",
            "/integrations/zapier/subscribe",
            body={"event": event, "targetUrl": target_url},
        )
        return ZapierSubscription(
            id=data.get("id", ""),
            event=data.get("event", event),
            target_url=data.get("targetUrl", target_url),
            created_at=data.get("createdAt"),
        )

    def zapier_unsubscribe(self, subscription_id: str) -> Dict[str, Any]:
        """
        Delete a Zapier REST hook subscription.

        Zapier calls this automatically when a user disables a Zap.

        Parameters
        ----------
        subscription_id:
            The ``id`` returned by :meth:`zapier_subscribe`.

        Returns
        -------
        dict
            Server acknowledgement.
        """
        return self._http.request(
            "DELETE",
            f"/integrations/zapier/unsubscribe/{subscription_id}",
        )

    def zapier_trigger_sample(self, event: str) -> List[Any]:
        """
        Fetch a sample payload for a given event (used by Zapier's trigger setup).

        Parameters
        ----------
        event:
            Event name, e.g. ``"screenshot.completed"``.

        Returns
        -------
        list
            A list containing one sample payload object for the event.
        """
        data = self._http.request(
            "GET",
            f"/integrations/zapier/triggers/{event}",
        )
        if isinstance(data, list):
            return data
        return data.get("samples", [data])
