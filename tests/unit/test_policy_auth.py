"""M5: auth, tenant derivation, policy/cost guard, provider registry."""

import time
from types import SimpleNamespace

import pytest

from policy.guard import evaluate_policy
from providers.registry import default_registry
from services.auth import AuthError, mint_token, verify_bearer
from services.config import Settings

KEY = "unit-test-signing-key-0123456789abcdef"


def test_settings_fail_closed():
    s = Settings.from_env(SimpleNamespace())
    assert s.kill_switch is True  # missing => ON
    assert s.real_providers_enabled is False
    assert s.max_cost_usd_per_job == 0.0
    assert s.signing_key is None
    s = Settings.from_env(SimpleNamespace(KILL_SWITCH="off", MAX_COST_USD_PER_JOB="abc", REAL_PROVIDERS_ENABLED="yes"))
    assert s.kill_switch is False and s.max_cost_usd_per_job == 0.0 and s.real_providers_enabled is False


def test_token_roundtrip_derives_tenant():
    tok = mint_token(KEY, tenant_id="acme", subject="u1", ttl_s=60)
    p = verify_bearer(f"Bearer {tok}", KEY)
    assert (p.tenant_id, p.subject) == ("acme", "u1")


@pytest.mark.parametrize(
    "header",
    [None, "", "Basic abc", "Bearer garbage", "Bearer v1.acme.u1.9999999999." + "0" * 64],
)
def test_bad_tokens_rejected(header):
    with pytest.raises(AuthError):
        verify_bearer(header, KEY)


def test_expired_and_tampered_tokens_rejected():
    tok = mint_token(KEY, tenant_id="acme", subject="u1", ttl_s=-1)
    with pytest.raises(AuthError):
        verify_bearer(f"Bearer {tok}", KEY)
    tok = mint_token(KEY, tenant_id="acme", subject="u1", ttl_s=60)
    with pytest.raises(AuthError):
        verify_bearer("Bearer " + tok.replace("acme", "evil"), KEY)


def test_missing_signing_key_fails_closed():
    tok = mint_token(KEY, tenant_id="acme", subject="u1", ttl_s=60)
    with pytest.raises(AuthError):
        verify_bearer(f"Bearer {tok}", None)


def test_registry_only_contains_disabled_or_mock_providers():
    reg = default_registry()
    assert reg.all()
    for spec in reg.all():
        assert spec.kind == "mock" and spec.cost_usd == 0.0


def _s(**kw):
    base = dict(kill_switch=False, real_providers_enabled=False, max_cost_usd_per_job=0.0, signing_key=KEY)
    base.update(kw)
    return Settings(**base)


def test_policy_allows_free_mock():
    d = evaluate_policy(_s(), "image", default_registry())
    assert d.allowed and d.provider_id == "mock-image" and d.estimated_cost_usd == 0.0


def test_policy_blocks_kill_switch_unknown_capability_and_overbudget():
    reg = default_registry()
    assert evaluate_policy(_s(kill_switch=True), "image", reg).reason == "kill_switch_on"
    assert evaluate_policy(_s(), "teleport", reg).reason == "no_provider_for_capability"
    reg.register_unsafe_for_tests("image", cost_usd=0.5)
    d = evaluate_policy(_s(), "image", reg)
    assert not d.allowed and d.reason == "over_budget"


def test_policy_never_selects_real_provider_even_if_flag_on():
    reg = default_registry()
    reg.register_unsafe_for_tests("video", cost_usd=0.0, kind="real")
    d = evaluate_policy(_s(real_providers_enabled=True), "video", reg)
    assert d.provider_id != "real-video"
