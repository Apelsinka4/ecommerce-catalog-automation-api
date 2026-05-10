from __future__ import annotations

import os
from secrets import compare_digest

from fastapi import Header, HTTPException


def require_api_key(
    x_api_key: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> None:
    expected_key = os.environ.get("ADMIN_API_KEY", "dev-admin-key")
    provided_key = x_api_key or _bearer_token(authorization)

    if not provided_key or not compare_digest(provided_key, expected_key):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


def _bearer_token(value: str | None) -> str | None:
    if not value:
        return None
    scheme, _, token = value.partition(" ")
    if scheme.lower() != "bearer":
        return None
    return token.strip() or None
