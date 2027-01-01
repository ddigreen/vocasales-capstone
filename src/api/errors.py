"""Errors that the Web App can show: a stable code and a sentence for the user."""

from __future__ import annotations

from fastapi import HTTPException


def problem(status: int, code: str, message: str, **extra) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message, **extra})


def not_found() -> HTTPException:
    # The same answer for "does not exist" and "not yours", so scope is not revealed (FR-2).
    return problem(404, "not_found", "This record does not exist or is outside your access.")
