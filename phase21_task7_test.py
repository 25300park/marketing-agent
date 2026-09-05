from phase21_rollback import (
    PHASE21_ROLLBACK_VERSION,
    build_rollback_evidence,
    evaluate_post_rollback_readiness,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 7 ROLLBACK CONTRACT ===")

ok(
    PHASE21_ROLLBACK_VERSION == "PHASE21_ROLLBACK/v1",
    "P21_7_VERSION",
)

evidence = build_rollback_evidence(
    rollback_id="RB-1",
    reason="provider incident",
    affected_scope=["FACEBOOK", "CMP-1"],
    target_mode="MOCK",
    authorized_by="CEO",
    authorization_id="AUTH-RB-1",
    evidence_refs=["EV-RB-1"],
    requested_at="2026-08-27T17:00:00+09:00",
)

ok(evidence["target_mode"] == "MOCK", "P21_7_TARGET_MODE_MOCK")
ok(evidence["automatic_execution"] is False, "P21_7_NO_AUTOMATIC_ROLLBACK")
ok(evidence["execution_authority"] == "NONE", "P21_7_NO_EXECUTION_AUTHORITY")
ok(len(evidence["fingerprint"]) == 64, "P21_7_FINGERPRINT_SHA256")

ready = evaluate_post_rollback_readiness(evidence)
ok(ready["state"] == "READY", "P21_7_POST_ROLLBACK_READY")
ok(ready["rollback_required"] is False, "P21_7_ROLLBACK_NOT_PENDING")

canary_evidence = build_rollback_evidence(
    rollback_id="RB-2",
    reason="partial channel incident",
    affected_scope=["FACEBOOK"],
    target_mode="CANARY",
    authorized_by="CEO",
    authorization_id="AUTH-RB-2",
    evidence_refs=["EV-RB-2"],
    requested_at="2026-08-27T17:05:00+09:00",
)
ok(canary_evidence["target_mode"] == "CANARY", "P21_7_TARGET_MODE_CANARY")

for target in ("LIVE", "UNKNOWN", ""):
    try:
        build_rollback_evidence(
            rollback_id="RB-X",
            reason="invalid target",
            affected_scope=["FACEBOOK"],
            target_mode=target,
            authorized_by="CEO",
            authorization_id="AUTH-X",
            evidence_refs=["EV-X"],
            requested_at="2026-08-27T17:10:00+09:00",
        )
    except ValueError:
        pass
    else:
        raise AssertionError("P21_7_LIVE_OR_UNKNOWN_TARGET_REJECTED")
print("P21_7_LIVE_OR_UNKNOWN_TARGET_REJECTED = PASS")

for bad_kwargs, marker in [
    ({"authorized_by": ""}, "P21_7_AUTHORIZED_BY_REQUIRED"),
    ({"authorization_id": ""}, "P21_7_AUTHORIZATION_ID_REQUIRED"),
    ({"evidence_refs": []}, "P21_7_EVIDENCE_REQUIRED"),
    ({"affected_scope": []}, "P21_7_SCOPE_REQUIRED"),
    ({"reason": ""}, "P21_7_REASON_REQUIRED"),
]:
    base = dict(
        rollback_id="RB-BAD",
        reason="reason",
        affected_scope=["FACEBOOK"],
        target_mode="MOCK",
        authorized_by="CEO",
        authorization_id="AUTH-BAD",
        evidence_refs=["EV-BAD"],
        requested_at="2026-08-27T17:15:00+09:00",
    )
    base.update(bad_kwargs)
    try:
        build_rollback_evidence(**base)
    except ValueError:
        print(marker, "= PASS")
    else:
        raise AssertionError(marker)

tampered = dict(evidence)
tampered["target_mode"] = "CANARY"
tampered_result = evaluate_post_rollback_readiness(tampered)
ok(tampered_result["state"] == "BLOCKED", "P21_7_TAMPER_BLOCKED")
ok(
    tampered_result["reason"] == "ROLLBACK_FINGERPRINT_MISMATCH",
    "P21_7_TAMPER_REASON",
)

missing_auth = dict(evidence)
missing_auth["authorization_id"] = ""
missing_auth.pop("fingerprint", None)
missing_auth_result = evaluate_post_rollback_readiness(missing_auth)
ok(missing_auth_result["state"] == "BLOCKED", "P21_7_MISSING_AUTH_BLOCKED")

repeat = build_rollback_evidence(
    rollback_id="RB-1",
    reason="provider incident",
    affected_scope=["FACEBOOK", "CMP-1"],
    target_mode="MOCK",
    authorized_by="CEO",
    authorization_id="AUTH-RB-1",
    evidence_refs=["EV-RB-1"],
    requested_at="2026-08-27T17:00:00+09:00",
)
ok(repeat["fingerprint"] == evidence["fingerprint"], "P21_7_DETERMINISTIC")

for forbidden in (
    "execute",
    "publish",
    "provider_change",
    "budget_change",
    "secret",
    "token",
    "api_key",
):
    ok(forbidden not in evidence, f"P21_7_NO_{forbidden.upper()}_FIELD")

print("PHASE21_TASK7 = PASS")
