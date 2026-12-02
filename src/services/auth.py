"""Minimal HMAC-SHA256 bearer tokens.

Token: ``v1.<tenant_id>.<subject>.<exp_unix>.<hex_signature>``.
The tenant is derived ONLY from a verified token, never from request bodies.
This is a self-contained foundation; replace with the owner's chosen IdP
(e.g. Cloudflare Access JWT) before production.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import time
from dataclasses import dataclass

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class AuthError(Exception):
    """Authentication failed. Message is safe to return to clients."""


@dataclass(frozen=True)
class Principal:
    tenant_id: str
    subject: str


def _sign(key: str, payload: str) -> str:
    return hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()


def mint_token(key: str, *, tenant_id: str, subject: str, ttl_s: int, now: float | None = None) -> str:
    if not (_ID_RE.match(tenant_id) and _ID_RE.match(subject)):
        raise ValueError("tenant_id/subject must match [A-Za-z0-9_-]{1,64}")
    exp = int((now if now is not None else time.time()) + ttl_s)
    payload = f"v1.{tenant_id}.{subject}.{exp}"
    return f"{payload}.{_sign(key, payload)}"


def verify_bearer(header: str | None, key: str | None, now: float | None = None) -> Principal:
    if not key:
        raise AuthError("authentication unavailable")
    if not header or not header.startswith("Bearer "):
        raise AuthError("missing bearer token")
    parts = header[len("Bearer "):].strip().split(".")
    if len(parts) != 5 or parts[0] != "v1":
        raise AuthError("malformed token")
    _, tenant_id, subject, exp_s, sig = parts
    if not (_ID_RE.match(tenant_id) and _ID_RE.match(subject) and exp_s.isdigit()):
        raise AuthError("malformed token")
    expected = _sign(key, f"v1.{tenant_id}.{subject}.{exp_s}")
    if not hmac.compare_digest(expected, sig):
        raise AuthError("invalid token")
    if int(exp_s) <= (now if now is not None else time.time()):
        raise AuthError("token expired")
    return Principal(tenant_id=tenant_id, subject=subject)
