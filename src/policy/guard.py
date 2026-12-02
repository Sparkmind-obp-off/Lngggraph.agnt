"""Fail-closed provider policy: kill switch, real-provider block, cost guard."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from providers.registry import ProviderRegistry
from services.config import Settings


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    provider_id: str | None = None
    estimated_cost_usd: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def evaluate_policy(settings: Settings, capability: str, registry: ProviderRegistry) -> PolicyDecision:
    if settings.kill_switch:
        return PolicyDecision(False, "kill_switch_on")
    # Real providers are never selectable at this stage, regardless of flags.
    candidates = [s for s in registry.for_capability(capability) if s.kind == "mock" and s.enabled]
    if not candidates:
        return PolicyDecision(False, "no_provider_for_capability")
    spec = min(candidates, key=lambda s: (s.cost_usd, s.id))
    if spec.cost_usd > settings.max_cost_usd_per_job:
        return PolicyDecision(False, "over_budget", spec.id, spec.cost_usd)
    return PolicyDecision(True, "allowed", spec.id, spec.cost_usd)
