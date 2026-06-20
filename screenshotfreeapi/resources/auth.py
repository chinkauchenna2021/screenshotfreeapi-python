"""
Auth resource — account registration and JWT token management.

Endpoints
---------
POST /auth/register   → RegisterResult  (no auth)
POST /auth/token      → TokenResult     (email + password)
POST /auth/refresh    → TokenResult     (refresh_token)
"""

from .._http import HttpClient
from ..types import RegisterResult, TokenResult


class Auth:
    """
    Handles authentication operations.

    All three endpoints are unauthenticated at the HTTP level (they don't
    require an existing API key), but the SDK still sends ``api_key`` in the
    ``Authorization`` header for ``register`` and ``token`` because the
    underlying ``HttpClient`` always adds it.  The server ignores it on those
    routes.
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def register(self, email: str, password: str, name: str) -> RegisterResult:
        """
        Create a new ScreenshotFreeAPI account.

        Parameters
        ----------
        email:
            The user's email address.
        password:
            A strong password (min 8 characters recommended).
        name:
            Display name for the account.

        Returns
        -------
        RegisterResult
            Contains ``user_id``, ``email``, and ``api_key``.
            **The API key is shown once — store it immediately.**

        Raises
        ------
        ValidationError
            If the email is already registered or the password is too weak.
        ScreenshotFreeAPIError
            On any other server-side error.
        """
        data = self._http.request(
            "POST",
            "/auth/register",
            body={"email": email, "password": password, "name": name},
        )
        return RegisterResult(
            user_id=data["userId"],
            email=data["email"],
            api_key=data["apiKey"],
        )

    def get_token(self, email: str, password: str) -> TokenResult:
        """
        Obtain a management JWT for billing, workspace, and monitor endpoints.

        Parameters
        ----------
        email:
            Registered email address.
        password:
            Account password.

        Returns
        -------
        TokenResult
            Contains ``token``, ``expires_at``, and optionally
            ``refresh_token``.

        Raises
        ------
        AuthenticationError
            If the credentials are invalid.
        """
        data = self._http.request(
            "POST",
            "/auth/token",
            body={"email": email, "password": password},
        )
        return TokenResult(
            token=data["token"],
            expires_at=data["expiresAt"],
            refresh_token=data.get("refreshToken"),
        )

    def refresh_token(self, refresh_token: str) -> TokenResult:
        """
        Exchange a refresh token for a new access token.

        Parameters
        ----------
        refresh_token:
            The ``refresh_token`` value obtained from a previous
            :meth:`get_token` or :meth:`refresh_token` call.

        Returns
        -------
        TokenResult
            A fresh access token and its expiry.

        Raises
        ------
        AuthenticationError
            If the refresh token is invalid or expired.
        """
        data = self._http.request(
            "POST",
            "/auth/refresh",
            body={"refreshToken": refresh_token},
        )
        return TokenResult(
            token=data["token"],
            expires_at=data["expiresAt"],
            refresh_token=data.get("refreshToken"),
        )
