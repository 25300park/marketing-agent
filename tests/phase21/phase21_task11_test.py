from phase21_retry_policy import (
    PHASE21_RETRY_POLICY_VERSION,
    evaluate_retry,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 11 RETRY / FAIL-SAFE POLICY ===")

ok(
    PHASE21_RETRY_POLICY_VERSION == "PHASE21_RETRY_POLICY/v1",
    "P21_11_VERSION",
)

original = {
    "mode": "CANARY",
    "authorization_id": "AUTH-1",
    "lineage_refs": ["LIN-1"],
    "idempotency_status": "REGISTERED",
}

valid_auth = {
    "state": "AUTHORIZED",
    "authorized": True,
    "authorization_id": "AUTH-1",
    "authorized_mode": "CANARY",
}

clear_kill = {
    "state": "DISABLED",
    "active": False,
}

valid = evaluate_retry(
    original_request=original,
    current_authorization=valid_auth,
    kill_switch_state=clear_kill,
    attempt_count=1,
    max_attempts=3,
)
ok(valid["allowed"] is True, "P21_11_VALID_RETRY_ALLOWED")
ok(valid["reason"] == "RETRY_ALLOWED", "P21_11_VALID_RETRY_REASON")
ok(valid["mode"] == "CANARY", "P21_11_MODE_PRESERVED")
ok(valid["authorization_id"] == "AUTH-1", "P21_11_AUTH_PRESERVED")
ok(valid["lineage_refs"] == ["LIN-1"], "P21_11_LINEAGE_PRESERVED")

expired_auth = dict(valid_auth)
expired_auth["state"] = "EXPIRED"
expired_auth["authorized"] = False
expired = evaluate_retry(
    original_request=original,
    current_authorization=expired_auth,
    kill_switch_state=clear_kill,
    attempt_count=1,
    max_attempts=3,
)
ok(expired["allowed"] is False, "P21_11_EXPIRED_AUTH_BLOCKED")
ok(expired["reason"] == "AUTHORIZATION_NOT_VALID", "P21_11_EXPIRED_AUTH_REASON")

revoked_auth = dict(valid_auth)
revoked_auth["state"] = "REVOKED"
revoked_auth["authorized"] = False
revoked = evaluate_retry(
    original_request=original,
    current_authorization=revoked_auth,
    kill_switch_state=clear_kill,
    attempt_count=1,
    max_attempts=3,
)
ok(revoked["allowed"] is False, "P21_11_REVOKED_AUTH_BLOCKED")

killed = evaluate_retry(
    original_request=original,
    current_authorization=valid_auth,
    kill_switch_state={"state": "KILLED", "active": True},
    attempt_count=1,
    max_attempts=3,
)
ok(killed["allowed"] is False, "P21_11_KILL_SWITCH_BLOCKED")
ok(killed["reason"] == "KILL_SWITCH_ACTIVE", "P21_11_KILL_SWITCH_REASON")

conflict_request = dict(original)
conflict_request["idempotency_status"] = "IDEMPOTENCY_CONFLICT"
conflict = evaluate_retry(
    original_request=conflict_request,
    current_authorization=valid_auth,
    kill_switch_state=clear_kill,
    attempt_count=1,
    max_attempts=3,
)
ok(conflict["allowed"] is False, "P21_11_IDEMPOTENCY_CONFLICT_BLOCKED")
ok(conflict["reason"] == "IDEMPOTENCY_CONFLICT", "P21_11_IDEMPOTENCY_CONFLICT_REASON")

limit = evaluate_retry(
    original_request=original,
    current_authorization=valid_auth,
    kill_switch_state=clear_kill,
    attempt_count=3,
    max_attempts=3,
)
ok(limit["allowed"] is False, "P21_11_MAX_ATTEMPTS_BLOCKED")
ok(limit["reason"] == "MAX_RETRY_ATTEMPTS_REACHED", "P21_11_MAX_ATTEMPTS_REASON")

escalated_auth = dict(valid_auth)
escalated_auth["authorized_mode"] = "LIVE"
escalated = evaluate_retry(
    original_request=original,
    current_authorization=escalated_auth,
    kill_switch_state=clear_kill,
    attempt_count=1,
    max_attempts=3,
)
ok(escalated["allowed"] is False, "P21_11_AUTHORITY_ELEVATION_BLOCKED")
ok(escalated["reason"] == "RETRY_AUTHORITY_MISMATCH", "P21_11_AUTHORITY_ELEVATION_REASON")

missing_lineage = dict(original)
missing_lineage["lineage_refs"] = []
lineage = evaluate_retry(
    original_request=missing_lineage,
    current_authorization=valid_auth,
    kill_switch_state=clear_kill,
    attempt_count=1,
    max_attempts=3,
)
ok(lineage["allowed"] is False, "P21_11_MISSING_LINEAGE_BLOCKED")

print("PHASE21_TASK11 = PASS")
