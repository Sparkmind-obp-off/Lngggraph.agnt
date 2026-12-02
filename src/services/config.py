"""Typed runtime settings derived from Worker env vars/secrets.

Every setting fails closed: a missing or malformed value selects the safest
behaviour (kill switch ON, real providers OFF, zero budget, no auth key).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


def _read(env: Any, name: str) -> str | None:
    try:
        value = getattr(env, name, None)
    except Exception:  # JsProxy attribute errors
        return None
    if value is None:
        return None
    value = str(value).strip()
    return value or None


@dataclass(frozen=True)
class Settings:
    kill_switch: bool
    real_providers_enabled: bool
    max_cost_usd_per_job: float
    signing_key: str | None

    @classmethod
    def from_env(cls, env: Any) -> "Settings":
        kill = _read(env, "KILL_SWITCH")
        real = _read(env, "REAL_PROVIDERS_ENABLED")
        try:
            budget = float(_read(env, "MAX_COST_USD_PER_JOB") or "0")
            if not math.isfinite(budget) or budget < 0:
                budget = 0.0
        except ValueError:
            budget = 0.0
        key = _read(env, "AUTH_SIGNING_KEY")
        return cls(
            kill_switch=(kill or "").lower() != "off",
            real_providers_enabled=(real or "").lower() == "true",
            max_cost_usd_per_job=budget,
            signing_key=key if key and len(key) >= 32 else None,
        )
