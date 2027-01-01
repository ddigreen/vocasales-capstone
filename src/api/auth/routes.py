from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from ..errors import not_found, problem
from .security import COOKIE, PERMISSIONS, User, current_user, token_hash, verify_password

router = APIRouter(prefix="/api/auth")


class Credentials(BaseModel):
    email: str
    password: str


class DemoSignIn(BaseModel):
    email: str


def _start_session(request: Request, response: Response, user_id: int) -> None:
    settings = request.app.state.settings
    token = secrets.token_urlsafe(32)
    with request.app.state.pool.connection() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < now()")
        conn.execute("INSERT INTO sessions (token_hash, user_id, expires_at) "
                     "VALUES (%s, %s, now() + make_interval(hours => %s))",
                     (token_hash(token), user_id, settings.session_hours))
    response.set_cookie(COOKIE, token, max_age=settings.session_hours * 3600, httponly=True,
                        samesite="lax", secure=settings.cookie_secure)


@router.post("/login", status_code=204)
def login(body: Credentials, request: Request, response: Response) -> None:
    with request.app.state.pool.connection() as conn:
        row = conn.execute("SELECT user_id, password_hash FROM users WHERE email = lower(%s)",
                           (body.email.strip(),)).fetchone()
    if not verify_password(row["password_hash"] if row else None, body.password):
        raise problem(401, "wrong_credentials", "The email or password is wrong.")
    _start_session(request, response, row["user_id"])


@router.get("/demo-accounts")
def demo_accounts(request: Request) -> list[dict]:
    """Accounts for one-click sign-in. Empty unless the server runs in demo mode."""
    if not request.app.state.settings.demo_mode:
        return []
    with request.app.state.pool.connection() as conn:
        return conn.execute("SELECT u.email, u.full_name, u.role, t.name AS team_name FROM users u JOIN teams t USING (team_id) "
                            "WHERE u.is_demo ORDER BY u.user_id").fetchall()


@router.post("/demo-login", status_code=204)
def demo_login(body: DemoSignIn, request: Request, response: Response) -> None:
    if not request.app.state.settings.demo_mode:
        raise not_found()
    with request.app.state.pool.connection() as conn:
        row = conn.execute("SELECT user_id FROM users WHERE email = %s AND is_demo", (body.email,)).fetchone()
    if row is None:
        raise not_found()
    _start_session(request, response, row["user_id"])


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        with request.app.state.pool.connection() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = %s", (token_hash(token),))
    response.delete_cookie(COOKIE)


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    return {"user_id": user.user_id, "email": user.email, "full_name": user.full_name, "role": user.role,
            "team_name": user.team_name, "permissions": sorted(p for p in PERMISSIONS if user.can(p))}
