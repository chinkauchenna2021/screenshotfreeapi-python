"""
Billing resource — plan info, usage, upgrades, and cancellation.

All endpoints except ``list_plans`` require a management JWT obtained via
``POST /auth/token``.  Pass the JWT string as the first argument to each
method; the resource injects it as ``Authorization: Bearer <jwt>`` for that
single request (overriding the default API-key auth).

Endpoints
---------
GET  /billing/plans    → List[PlanInfo]          (no auth)
GET  /billing/plan     → SubscriptionInfo        (JWT)
GET  /billing/usage    → List[UsageDay]          (JWT)
POST /billing/upgrade  → UpgradeResult           (JWT)
GET  /billing/verify   → VerifyPaymentResult     (JWT)
POST /billing/cancel   → { message }             (JWT)
"""

from typing import Any, Dict, List

from .._http import HttpClient
from ..types import (
    PlanInfo,
    SubscriptionInfo,
    UpgradeResult,
    UsageDay,
    VerifyPaymentResult,
)


class Billing:
    """Manage billing plans, usage history, and subscription lifecycle."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _jwt_headers(self, jwt: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {jwt}"}

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def list_plans(self) -> List[PlanInfo]:
        """
        Return all available plan tiers.

        This endpoint requires **no authentication** — it is public.

        Returns
        -------
        List[PlanInfo]
            FREE, STARTER, GROWTH, BUSINESS, ENTERPRISE tiers with pricing
            and feature lists.
        """
        data = self._http.request("GET", "/billing/plans")
        plans = data if isinstance(data, list) else data.get("plans", [])
        result: List[PlanInfo] = []
        for p in plans:
            result.append(
                PlanInfo(
                    id=p.get("id", ""),
                    name=p.get("name", ""),
                    price_monthly=float(p.get("priceMonthly", p.get("price", 0))),
                    screenshots_per_month=int(
                        p.get("screenshotsPerMonth", p.get("screenshots", 0))
                    ),
                    requests_per_minute=int(
                        p.get("requestsPerMinute", p.get("rateLimit", 0))
                    ),
                    features=p.get("features", []),
                )
            )
        return result

    def get_current_plan(self, jwt: str) -> SubscriptionInfo:
        """
        Return the caller's current subscription and quota status.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.

        Returns
        -------
        SubscriptionInfo
        """
        data = self._http.request(
            "GET", "/billing/plan", headers=self._jwt_headers(jwt)
        )
        return SubscriptionInfo(
            plan=data.get("plan", ""),
            status=data.get("status", ""),
            screenshots_used=int(data.get("screenshotsUsed", 0)),
            screenshots_limit=int(data.get("screenshotsLimit", 0)),
            resets_at=data.get("resetsAt"),
            started_at=data.get("startedAt"),
            next_billing_date=data.get("nextBillingDate"),
        )

    def get_usage_history(self, jwt: str) -> List[UsageDay]:
        """
        Return the last 30 days of daily screenshot and request usage.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.

        Returns
        -------
        List[UsageDay]
            One entry per calendar day, ordered ascending by date.
        """
        data = self._http.request(
            "GET", "/billing/usage", headers=self._jwt_headers(jwt)
        )
        rows = data if isinstance(data, list) else data.get("usage", [])
        result: List[UsageDay] = []
        for row in rows:
            result.append(
                UsageDay(
                    date=row.get("date", ""),
                    screenshots=int(row.get("screenshots", 0)),
                    requests=int(row.get("requests", 0)),
                )
            )
        return result

    def upgrade_plan(self, jwt: str, plan: str) -> UpgradeResult:
        """
        Initiate a plan upgrade via Flutterwave checkout.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        plan:
            Target plan name: ``"STARTER"``, ``"GROWTH"``, ``"BUSINESS"``, or
            ``"ENTERPRISE"``.

        Returns
        -------
        UpgradeResult
            Contains ``payment_link`` (redirect URL), ``message``, and
            ``tx_ref`` (transaction reference for :meth:`verify_payment`).
        """
        data = self._http.request(
            "POST",
            "/billing/upgrade",
            body={"plan": plan},
            headers=self._jwt_headers(jwt),
        )
        return UpgradeResult(
            payment_link=data.get("paymentLink"),
            message=data.get("message"),
            tx_ref=data.get("txRef"),
        )

    def verify_payment(self, jwt: str, tx_ref: str) -> VerifyPaymentResult:
        """
        Verify a Flutterwave payment after the user returns from the checkout.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        tx_ref:
            Transaction reference returned by :meth:`upgrade_plan`.

        Returns
        -------
        VerifyPaymentResult
            Contains ``status``, ``plan``, and ``message``.
        """
        data = self._http.request(
            "GET",
            "/billing/verify",
            query={"tx_ref": tx_ref},
            headers=self._jwt_headers(jwt),
        )
        return VerifyPaymentResult(
            status=data.get("status", ""),
            plan=data.get("plan"),
            message=data.get("message"),
        )

    def cancel(self, jwt: str) -> Dict[str, Any]:
        """
        Cancel the current subscription.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.

        Returns
        -------
        dict
            Server acknowledgement, e.g. ``{"message": "Subscription cancelled."}``.
        """
        return self._http.request(
            "POST",
            "/billing/cancel",
            body={},
            headers=self._jwt_headers(jwt),
        )
