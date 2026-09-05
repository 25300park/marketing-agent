from phase21_live_readiness import (
    PHASE21_LIVE_READINESS_VERSION,
    evaluate_live_readiness,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 12 LIVE READINESS GATE ===")

ok(
    PHASE21_LIVE_READINESS_VERSION == "PHASE21_LIVE_READINESS/v1",
    "P21_12_VERSION",
)

base = {
    "mode": "CANARY",
    "human_authorization": {"state": "AUTHORIZED", "authorized": True},
    "channel_allowlist": {"allowed": True},
    "provider_capability": {"ready": True, "state": "READY"},
    "canary_policy": {"allowed": True},
    "kill_switch": {"state": "DISABLED", "active": False},
    "rollback": {"state": "READY"},
    "idempotency": {"status": "REGISTERED"},
    "lineage_valid": True,
    "audit_chain_valid": True,
    "data_safe": True,
}

ready = evaluate_live_readiness(base)
ok(ready["ready"] is True, "P21_12_READY")
ok(ready["state"] == "READY", "P21_12_READY_STATE")
ok(ready["execution_authority"] == "NONE", "P21_12_NO_EXECUTION_AUTHORITY")
ok(ready["approval_authority"] == "HUMAN_ONLY", "P21_12_HUMAN_APPROVAL_ONLY")

cases = [
    ("human_authorization", {"state": "EXPIRED", "authorized": False}, "AUTHORIZATION_INVALID"),
    ("channel_allowlist", {"allowed": False}, "CHANNEL_NOT_ALLOWED"),
    ("provider_capability", {"ready": False, "state": "BLOCKED"}, "PROVIDER_NOT_READY"),
    ("canary_policy", {"allowed": False}, "CANARY_POLICY_BLOCKED"),
    ("kill_switch", {"state": "KILLED", "active": True}, "KILL_SWITCH_ACTIVE"),
    ("rollback", {"state": "BLOCKED"}, "ROLLBACK_NOT_READY"),
    ("idempotency", {"status": "IDEMPOTENCY_CONFLICT"}, "IDEMPOTENCY_CONFLICT"),
]

for key, value, reason in cases:
    item = dict(base)
    item[key] = value
    result = evaluate_live_readiness(item)
    ok(result["ready"] is False, f"P21_12_{reason}_BLOCKED")
    ok(result["reason"] == reason, f"P21_12_{reason}_REASON")

for key, reason in [
    ("lineage_valid", "LINEAGE_INVALID"),
    ("audit_chain_valid", "AUDIT_CHAIN_INVALID"),
    ("data_safe", "DATA_NOT_SAFE"),
]:
    item = dict(base)
    item[key] = False
    result = evaluate_live_readiness(item)
    ok(result["ready"] is False, f"P21_12_{reason}_BLOCKED")

unknown = dict(base)
unknown.pop("provider_capability")
result = evaluate_live_readiness(unknown)
ok(result["ready"] is False, "P21_12_MISSING_INPUT_FAIL_CLOSED")
ok(result["state"] == "BLOCKED", "P21_12_MISSING_INPUT_BLOCKED_STATE")

repeat = evaluate_live_readiness(base)
ok(repeat == ready, "P21_12_DETERMINISTIC")

print("PHASE21_TASK12 = PASS")
