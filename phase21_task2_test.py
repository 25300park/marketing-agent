from phase21_human_authorization import (
    PHASE21_HUMAN_AUTHORIZATION_VERSION,
    AUTHORIZATION_STATES,
    build_human_authorization,
    validate_human_authorization,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 2 HUMAN AUTHORIZATION CONTRACT ===")

ok(
    PHASE21_HUMAN_AUTHORIZATION_VERSION == "PHASE21_HUMAN_AUTHORIZATION/v1",
    "P21_2_VERSION",
)
ok(
    all(x in AUTHORIZATION_STATES for x in (
        "NOT_REQUESTED", "PENDING", "AUTHORIZED", "REJECTED",
        "EXPIRED", "REVOKED", "UNKNOWN",
    )),
    "P21_2_STATES",
)

auth = build_human_authorization(
    authorization_id="AUTH-1",
    authorized_by="CEO",
    authorized_mode="CANARY",
    authorized_channels=["FACEBOOK"],
    authorized_providers=["META"],
    issued_at="2026-08-27T09:00:00+09:00",
    expires_at="2026-08-27T10:00:00+09:00",
    evidence_refs=["EV-1"],
)

ok(bool(auth["fingerprint"]), "P21_2_FINGERPRINT_PRESENT")
ok(len(auth["fingerprint"]) == 64, "P21_2_FINGERPRINT_SHA256")

expired = validate_human_authorization(auth, "2026-08-27T11:00:00+09:00")
ok(expired["state"] == "EXPIRED", "P21_2_EXPIRED_STATE")
ok(expired["authorized"] is False, "P21_2_EXPIRED_FAIL_CLOSED")

valid = validate_human_authorization(auth, "2026-08-27T09:30:00+09:00")
ok(valid["state"] == "AUTHORIZED", "P21_2_VALID_AUTHORIZED")
ok(valid["authorized"] is True, "P21_2_VALID_TRUE")

revoked_record = dict(auth)
revoked_record["revoked_at"] = "2026-08-27T09:20:00+09:00"
revoked = validate_human_authorization(revoked_record, "2026-08-27T09:30:00+09:00")
ok(revoked["state"] == "REVOKED", "P21_2_REVOKED_STATE")
ok(revoked["authorized"] is False, "P21_2_REVOKED_FAIL_CLOSED")

missing_evidence = build_human_authorization(
    authorization_id="AUTH-2",
    authorized_by="CEO",
    authorized_mode="CANARY",
    authorized_channels=["FACEBOOK"],
    authorized_providers=["META"],
    issued_at="2026-08-27T09:00:00+09:00",
    expires_at="2026-08-27T10:00:00+09:00",
    evidence_refs=[],
)
missing_result = validate_human_authorization(missing_evidence, "2026-08-27T09:30:00+09:00")
ok(missing_result["state"] == "UNKNOWN", "P21_2_MISSING_EVIDENCE_UNKNOWN")
ok(missing_result["authorized"] is False, "P21_2_MISSING_EVIDENCE_FAIL_CLOSED")

missing_scope = build_human_authorization(
    authorization_id="AUTH-3",
    authorized_by="CEO",
    authorized_mode="CANARY",
    authorized_channels=[],
    authorized_providers=["META"],
    issued_at="2026-08-27T09:00:00+09:00",
    expires_at="2026-08-27T10:00:00+09:00",
    evidence_refs=["EV-3"],
)
scope_result = validate_human_authorization(missing_scope, "2026-08-27T09:30:00+09:00")
ok(scope_result["state"] == "UNKNOWN", "P21_2_MISSING_SCOPE_UNKNOWN")
ok(scope_result["authorized"] is False, "P21_2_MISSING_SCOPE_FAIL_CLOSED")

auth_repeat = build_human_authorization(
    authorization_id="AUTH-1",
    authorized_by="CEO",
    authorized_mode="CANARY",
    authorized_channels=["FACEBOOK"],
    authorized_providers=["META"],
    issued_at="2026-08-27T09:00:00+09:00",
    expires_at="2026-08-27T10:00:00+09:00",
    evidence_refs=["EV-1"],
)
ok(auth_repeat["fingerprint"] == auth["fingerprint"], "P21_2_DETERMINISTIC_FINGERPRINT")

ok("secret" not in auth, "P21_2_NO_SECRET_FIELD")
ok("token" not in auth, "P21_2_NO_TOKEN_FIELD")
ok("api_key" not in auth, "P21_2_NO_API_KEY_FIELD")

print("PHASE21_TASK2 = PASS")
