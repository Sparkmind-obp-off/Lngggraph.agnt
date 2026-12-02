"""Provider capability registry.

Real providers are intentionally not implemented. A spec of kind ``real`` can
be registered (to model the future contract) but is always disabled and is
never selectable by the policy guard.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CAPABILITIES = ("image", "video", "audio", "text")


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    capability: str
    kind: str  # "mock" | "real"
    cost_usd: float
    enabled: bool
    cost_source: str = "mock: zero cost by construction"
    license_evidence: str = "n/a (in-repo deterministic mock)"


@dataclass
class ProviderRegistry:
    _specs: dict[str, ProviderSpec] = field(default_factory=dict)

    def register(self, spec: ProviderSpec) -> None:
        if spec.kind != "mock" and spec.enabled:
            raise ValueError("real providers cannot be registered as enabled")
        self._specs[spec.id] = spec

    def register_unsafe_for_tests(self, capability: str, *, cost_usd: float, kind: str = "mock") -> None:
        """Register a spec with arbitrary cost to exercise policy gates."""
        self.register(ProviderSpec(f"{kind}-{capability}", capability, kind, cost_usd, enabled=kind == "mock"))

    def for_capability(self, capability: str) -> list[ProviderSpec]:
        return [s for s in self._specs.values() if s.capability == capability]

    def all(self) -> list[ProviderSpec]:
        return list(self._specs.values())

    def capabilities(self) -> set[str]:
        return {s.capability for s in self._specs.values()}


def default_registry() -> ProviderRegistry:
    reg = ProviderRegistry()
    for cap in CAPABILITIES:
        reg.register(ProviderSpec(f"mock-{cap}", cap, "mock", 0.0, enabled=True))
    return reg
