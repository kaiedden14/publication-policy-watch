"""Shared API dependencies: DB session and (optional) admin auth."""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session

from ..config import admin_token
from ..db import get_session


def session_dep() -> Session:
    yield from get_session()


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    """No-op unless ADMIN_TOKEN is configured; then mutating routes require the header."""
    token = admin_token()
    if token and x_admin_token != token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid or missing admin token"
        )
