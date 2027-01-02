"""Passwords (Argon2), sessions, the permission matrix (FR-1) and the data scope (FR-2)."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, Request

from ..errors import problem

COOKIE = "vocasales_session"
_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash(secrets.token_hex(16))  # checked for unknown emails, so timing reveals nothing

PERMISSIONS: dict[str, set[str]] = {
    "deals.read": {"representative", "manager", "analyst"},
    "deals.import": {"manager"},
    "calls.upload": {"representative"},
    "calls.read": {"representative", "manager", "analyst"},
    "calls.review": {"representative", "manager"},
    "dashboard.read": {"manager", "analyst"},
    "dashboard.export": {"analyst"},
    "records.manage": {"administrator"},
}


@dataclass(frozen=True)
class User:
    user_id: int
    team_id: int
    email: str
    full_name: str
    role: str
    team_name: str

    def can(self, permission: str) -> bool:
        return self.role in PERMISSIONS[permission]


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, InvalidHashError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(request: Request) -> User:
    token = request.cookies.get(COOKIE)
    row = None
    if token:
        with request.app.state.pool.connection() as conn:
            row = conn.execute(
                "SELECT u.user_id, u.team_id, u.email, u.full_name, u.role, t.name AS team_name "
                "FROM sessions s JOIN users u USING (user_id) JOIN teams t USING (team_id) "
                "WHERE s.token_hash = %s AND s.expires_at > now()", (token_hash(token),)).fetchone()
    if row is None:
        raise problem(401, "not_signed_in", "Sign in to continue.")
    return User(**row)


def require(permission: str):
    """Dependency for a route: 401 without a session, 403 when the role does not have the permission."""
    def check(user: User = Depends(current_user)) -> User:
        if not user.can(permission):
            raise problem(403, "forbidden", f"The role '{user.role}' cannot do this.")
        return user
    return check


def deal_scope(user: User) -> tuple[str, dict]:
    """SQL condition on alias `d` (deals): a representative sees own deals, other roles see the team."""
    if user.role == "representative":
        return "d.team_id = %(scope_team)s AND d.representative_id = %(scope_user)s", {
            "scope_team": user.team_id, "scope_user": user.user_id}
    return "d.team_id = %(scope_team)s", {"scope_team": user.team_id}
