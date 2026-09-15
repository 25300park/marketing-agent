# -*- coding: utf-8 -*-
from executive_decision_safety import validate_executive_decision_payload

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 15 DATA SAFETY ===")

safe = validate_executive_decision_payload({
    "decision_id": "DEC-1",
    "scope_type": "CAMPAIGN",
    "summary": "Campaign performance review required.",
    "evidence_refs": ["EV-1"],
})
require(safe["safe"] is True, "EI_8315_SAFE_PAYLOAD")
require(safe["readiness"] == "READY", "EI_8315_SAFE_READY")

unsafe_secret = validate_executive_decision_payload({
    "decision_id": "DEC-2",
    "api_key": "secret-value",
})
require(unsafe_secret["safe"] is False, "EI_8315_API_KEY_BLOCKED")
require(unsafe_secret["readiness"] == "BLOCKED", "EI_8315_SECRET_BLOCKED")

unsafe_nested = validate_executive_decision_payload({
    "decision_id": "DEC-3",
    "context": {
        "customer": {
            "email": "person@example.com",
            "phone": "+639000000000",
        }
    },
})
require(unsafe_nested["safe"] is False, "EI_8315_NESTED_PII_BLOCKED")

unsafe_token = validate_executive_decision_payload({
    "authorization": "Bearer abc",
})
require(unsafe_token["safe"] is False, "EI_8315_AUTH_HEADER_BLOCKED")

unsafe_password = validate_executive_decision_payload({
    "provider": {
        "password": "pw123",
    }
})
require(unsafe_password["safe"] is False, "EI_8315_PASSWORD_BLOCKED")

empty = validate_executive_decision_payload({})
require(empty["safe"] is False, "EI_8315_EMPTY_NOT_SAFE")
require(
    empty["readiness"] in {"UNKNOWN", "BLOCKED"},
    "EI_8315_EMPTY_NOT_PROMOTED",
)

require(
    "sanitized_payload" not in unsafe_nested,
    "EI_8315_NO_SANITIZE_AND_PROMOTE",
)

repeat_a = validate_executive_decision_payload({
    "decision_id": "DEC-1",
    "scope_type": "CAMPAIGN",
})
repeat_b = validate_executive_decision_payload({
    "scope_type": "CAMPAIGN",
    "decision_id": "DEC-1",
})
require(
    repeat_a["violations"] == repeat_b["violations"],
    "EI_8315_DETERMINISTIC",
)

require(
    safe["execution_authority"] == "NONE"
    and safe["approval_authority"] == "NONE",
    "EI_8315_NO_AUTHORITY",
)

print("PHASE8_3_TASK15 = PASS")
