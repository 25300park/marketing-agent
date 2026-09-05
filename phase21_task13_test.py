from phase21_secret_boundary import (
    PHASE21_SECRET_BOUNDARY_VERSION,
    scan_for_secret_exposure,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 13 SECRET BOUNDARY ===")

ok(
    PHASE21_SECRET_BOUNDARY_VERSION == "PHASE21_SECRET_BOUNDARY/v1",
    "P21_13_VERSION",
)

safe_payload = {
    "provider": "META",
    "credential_ref": "credref:meta-production-01",
    "evidence_refs": ["EV-1"],
    "nested": {
        "channel": "FACEBOOK",
        "mode": "CANARY",
    },
}
safe = scan_for_secret_exposure(safe_payload)
ok(safe["safe"] is True, "P21_13_SAFE_PAYLOAD")
ok(safe["state"] == "SAFE", "P21_13_SAFE_STATE")

for payload, marker in [
    ({"password": "abc123"}, "P21_13_PASSWORD_BLOCKED"),
    ({"secret": "abc123"}, "P21_13_SECRET_BLOCKED"),
    ({"token": "abc123"}, "P21_13_TOKEN_BLOCKED"),
    ({"api_key": "abc123"}, "P21_13_API_KEY_BLOCKED"),
    ({"authorization": "Bearer abc"}, "P21_13_AUTHORIZATION_BLOCKED"),
    ({"cookie": "session=abc"}, "P21_13_COOKIE_BLOCKED"),
    ({"private_key": "-----BEGIN PRIVATE KEY-----"}, "P21_13_PRIVATE_KEY_BLOCKED"),
    ({"nested": {"token": "abc123"}}, "P21_13_NESTED_SECRET_BLOCKED"),
    ([{"safe": 1}, {"password": "abc"}], "P21_13_LIST_NESTED_BLOCKED"),
]:
    result = scan_for_secret_exposure(payload)
    ok(result["safe"] is False, marker)

opaque = scan_for_secret_exposure({
    "credential_ref": "credref:meta-production-01",
    "provider": "META",
})
ok(opaque["safe"] is True, "P21_13_OPAQUE_CREDENTIAL_REF_ALLOWED")

bad_opaque = scan_for_secret_exposure({
    "credential_ref": "sk-live-secret-value",
})
ok(bad_opaque["safe"] is False, "P21_13_BAD_CREDENTIAL_REF_BLOCKED")
ok(
    bad_opaque["reason"] == "UNSAFE_CREDENTIAL_REFERENCE",
    "P21_13_BAD_CREDENTIAL_REF_REASON",
)

empty = scan_for_secret_exposure({})
ok(empty["safe"] is False, "P21_13_EMPTY_NOT_SAFE")
ok(empty["state"] == "BLOCKED", "P21_13_EMPTY_BLOCKED")

repeat = scan_for_secret_exposure(safe_payload)
ok(repeat == safe, "P21_13_DETERMINISTIC")

print("PHASE21_TASK13 = PASS")
