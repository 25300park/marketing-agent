from pathlib import Path

print("=== PHASE 21 TASK 18 FULL E2E / CANARY SIMULATION ===")

from phase21_canary_simulation import run_canary_simulation
from phase21_idempotency import IdempotencyRegistry, canonical_delivery_identity

def base_bundle():
    return {
        "now_iso": "2026-08-27T09:30:00+09:00",
        "requested_at": "2026-08-27T09:30:00+09:00",
        "completed_at": "2026-08-27T09:30:01+09:00",
        "mode": "CANARY",
        "channel": "FACEBOOK",
        "provider": "META",
        "environment": "production",
        "content_class": "POST",
        "campaign_id": "CMP-1",
        "scope_id": "CMP-1",
        "content_identity": "CONTENT-001",
        "idempotency_key": "IDEMP-18-1",
        "attempt_count": 1,
        "attempts_in_window": 1,
        "requested_cost": 20.0,
        "payload": {
            "provider": "META",
            "credential_ref": "credref:meta-production-01",
            "evidence_refs": ["EV-18"],
        },
        "authorization": {
            "authorization_id": "AUTH-18",
            "authorized_by": "CEO",
            "authorized_mode": "CANARY",
            "authorized_channels": ["FACEBOOK"],
            "authorized_providers": ["META"],
            "issued_at": "2026-08-27T09:00:00+09:00",
            "expires_at": "2026-08-27T10:00:00+09:00",
            "evidence_refs": ["EV-AUTH-18"],
        },
        "allowlist": {
            "channel": "FACEBOOK",
            "provider": "META",
            "environment": "production",
            "mode_ceiling": "CANARY",
            "content_classes": ["POST"],
            "scope_ids": ["CMP-1"],
            "effective_at": "2026-08-27T09:00:00+09:00",
            "expires_at": "2026-08-27T10:00:00+09:00",
            "evidence_refs": ["EV-ALLOW-18"],
            "version": "P21-ALLOW/v1",
        },
        "provider_capability": {
            "provider": "META",
            "environment": "production",
            "supported_modes": ["MOCK", "CANARY"],
            "credential_ref": "credref:meta-production-01",
            "health_state": "HEALTHY",
            "evidence_refs": ["EV-PROVIDER-18"],
        },
        "canary_policy": {
            "max_attempts": 3,
            "allowed_channels": ["FACEBOOK"],
            "allowed_scope_ids": ["CMP-1"],
            "start_at": "2026-08-27T09:00:00+09:00",
            "end_at": "2026-08-27T10:00:00+09:00",
            "rate_limit": 5,
            "budget_ceiling": 100.0,
            "auto_promote_to_live": False,
            "evidence_refs": ["EV-CANARY-18"],
        },
        "budget_rate_policy": {
            "budget_ceiling": 100.0,
            "rate_ceiling": 5,
            "window_seconds": 60,
            "evidence_refs": ["EV-BUDGET-18"],
            "policy_version": "P21-BUDGET/v1",
        },
        "kill_switch_state": "DISABLED",
        "lineage_refs": ["LIN-18"],
        "evidence_refs": ["EV-18"],
    }

valid = run_canary_simulation(base_bundle())
assert valid["status"] == "COMPLETED"
assert valid["mode"] == "CANARY"
assert valid["simulated"] is True
assert valid["external_delivery"] == "NO_EXTERNAL_DELIVERY"
assert valid["execution_authority"] == "NONE"
assert valid["network_used"] is False
assert valid["receipt"]["external_delivery"] == "NO_EXTERNAL_DELIVERY"
assert valid["audit"]["event_type"] == "CANARY_SIMULATION_COMPLETED"
print("P21_18_VALID_CANARY_COMPLETED = PASS")

expired = base_bundle()
expired["now_iso"] = "2026-08-27T11:00:00+09:00"
r = run_canary_simulation(expired)
assert r["status"] == "BLOCKED"
assert r["reason"] == "AUTHORIZATION_EXPIRED"
print("P21_18_EXPIRED_AUTH_BLOCKED = PASS")

killed = base_bundle()
killed["kill_switch_state"] = "KILLED"
r = run_canary_simulation(killed)
assert r["status"] == "BLOCKED"
assert r["reason"] == "KILL_SWITCH_ACTIVE"
print("P21_18_KILLED_BLOCKED = PASS")

unsafe = base_bundle()
unsafe["payload"] = {"token": "unsafe-secret"}
r = run_canary_simulation(unsafe)
assert r["status"] == "BLOCKED"
assert r["reason"] == "SECRET_EXPOSURE"
print("P21_18_SECRET_BLOCKED = PASS")

rate = base_bundle()
rate["attempts_in_window"] = 6
r = run_canary_simulation(rate)
assert r["status"] == "BLOCKED"
assert r["reason"] == "RATE_LIMIT_REACHED"
print("P21_18_RATE_BLOCKED = PASS")

conflict = base_bundle()
conflict["idempotency_key"] = "IDEMP-CONFLICT-18"
registry = IdempotencyRegistry()
other = {
    "mode": "CANARY",
    "channel": "FACEBOOK",
    "provider": "META",
    "campaign_id": "CMP-1",
    "scope_id": "CMP-1",
    "authorization_id": "AUTH-18",
    "content_identity": "DIFFERENT-CONTENT",
}
registry.register_delivery_attempt(
    idempotency_key="IDEMP-CONFLICT-18",
    request_fingerprint=canonical_delivery_identity(other),
)
conflict["idempotency_registry"] = registry
r = run_canary_simulation(conflict)
assert r["status"] == "BLOCKED"
assert r["reason"] == "IDEMPOTENCY_CONFLICT"
print("P21_18_IDEMPOTENCY_CONFLICT_BLOCKED = PASS")

source = Path(__file__).with_name("phase21_canary_simulation.py").read_text(encoding="utf-8")
for forbidden in (
    "import requests", "from requests", "import httpx", "from httpx",
    "import urllib", "from urllib", "import socket", "from socket",
):
    assert forbidden not in source
print("P21_18_ZERO_NETWORK_SOURCE = PASS")

print("PHASE21_TASK18 = PASS")
