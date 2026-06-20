"""
Workspaces resource — team workspace management.

All endpoints require a management JWT obtained via ``POST /auth/token``.

Endpoints
---------
POST   /workspaces                        → Workspace            (JWT)
GET    /workspaces                        → List[Workspace]      (JWT)
GET    /workspaces/{id}                   → Workspace            (JWT)
POST   /workspaces/{id}/invite            → { message }          (JWT)
PATCH  /workspaces/{id}/members/{uid}     → { message }          (JWT)
DELETE /workspaces/{id}/members/{uid}     → { message }          (JWT)
"""

from typing import Any, Dict, List

from .._http import HttpClient
from ..types import Workspace, WorkspaceMember


class Workspaces:
    """Create and manage team workspaces and their members."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _jwt_headers(self, jwt: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {jwt}"}

    def _parse_workspace(self, data: Dict[str, Any]) -> Workspace:
        members = [
            WorkspaceMember(
                user_id=m.get("userId", ""),
                email=m.get("email", ""),
                role=m.get("role", "member"),
                joined_at=m.get("joinedAt"),
            )
            for m in data.get("members", [])
        ]
        return Workspace(
            id=data.get("id", ""),
            name=data.get("name", ""),
            owner_id=data.get("ownerId", ""),
            created_at=data.get("createdAt"),
            members=members,
        )

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def create(self, jwt: str, name: str) -> Workspace:
        """
        Create a new team workspace.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        name:
            Human-readable workspace name.

        Returns
        -------
        Workspace
        """
        data = self._http.request(
            "POST",
            "/workspaces",
            body={"name": name},
            headers=self._jwt_headers(jwt),
        )
        return self._parse_workspace(data)

    def list(self, jwt: str) -> List[Workspace]:
        """
        List all workspaces the authenticated user belongs to.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.

        Returns
        -------
        List[Workspace]
        """
        data = self._http.request(
            "GET", "/workspaces", headers=self._jwt_headers(jwt)
        )
        rows = data if isinstance(data, list) else data.get("workspaces", [])
        return [self._parse_workspace(w) for w in rows]

    def get(self, jwt: str, workspace_id: str) -> Workspace:
        """
        Fetch a single workspace by ID including its member list.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        workspace_id:
            ID of the workspace to fetch.

        Returns
        -------
        Workspace
        """
        data = self._http.request(
            "GET",
            f"/workspaces/{workspace_id}",
            headers=self._jwt_headers(jwt),
        )
        return self._parse_workspace(data)

    def invite(
        self, jwt: str, workspace_id: str, email: str, role: str
    ) -> Dict[str, Any]:
        """
        Invite a user to a workspace by email.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        workspace_id:
            Target workspace ID.
        email:
            Email address of the person to invite.
        role:
            ``"admin"`` or ``"member"``.

        Returns
        -------
        dict
            Server acknowledgement, e.g. ``{"message": "Invitation sent."}``.
        """
        return self._http.request(
            "POST",
            f"/workspaces/{workspace_id}/invite",
            body={"email": email, "role": role},
            headers=self._jwt_headers(jwt),
        )

    def update_member_role(
        self, jwt: str, workspace_id: str, user_id: str, role: str
    ) -> Dict[str, Any]:
        """
        Change a workspace member's role.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        workspace_id:
            Workspace ID.
        user_id:
            User ID of the member whose role to change.
        role:
            New role: ``"admin"`` or ``"member"``.

        Returns
        -------
        dict
        """
        return self._http.request(
            "PATCH",
            f"/workspaces/{workspace_id}/members/{user_id}",
            body={"role": role},
            headers=self._jwt_headers(jwt),
        )

    def remove_member(
        self, jwt: str, workspace_id: str, user_id: str
    ) -> Dict[str, Any]:
        """
        Remove a member from a workspace.

        Parameters
        ----------
        jwt:
            Management JWT from ``POST /auth/token``.
        workspace_id:
            Workspace ID.
        user_id:
            User ID of the member to remove.

        Returns
        -------
        dict
        """
        return self._http.request(
            "DELETE",
            f"/workspaces/{workspace_id}/members/{user_id}",
            headers=self._jwt_headers(jwt),
        )
