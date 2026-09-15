from src.foundations.phase21_live_mode_contracts import (
    PHASE21_LIVE_MODE_CONTRACT_VERSION,
    LIVE_MODES,
    LIVE_CONTROL_STATES,
    validate_mode_transition,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 1 LIVE MODE CONTRACT ===")

ok(
    PHASE21_LIVE_MODE_CONTRACT_VERSION == "PHASE21_LIVE_MODE_CONTRACT/v1",
    "P21_1_VERSION",
)
ok(LIVE_MODES == ("MOCK", "CANARY", "LIVE"), "P21_1_MODES")
ok(
    all(x in LIVE_CONTROL_STATES for x in (
        "DISABLED",
        "CANARY_READY",
        "CANARY_ACTIVE",
        "LIVE_READY",
        "LIVE_ACTIVE",
        "KILLED",
        "ROLLBACK_REQUIRED",
        "UNKNOWN",
    )),
    "P21_1_CONTROL_STATES",
)

r = validate_mode_transition("MOCK", "CANARY", False)
ok(r["allowed"] is False, "P21_1_MOCK_TO_CANARY_BLOCKED_WITHOUT_HUMAN")
ok(r["reason"] == "HUMAN_AUTHORIZATION_REQUIRED", "P21_1_HUMAN_AUTH_REQUIRED_REASON")

r = validate_mode_transition("MOCK", "CANARY", True)
ok(r["allowed"] is True, "P21_1_MOCK_TO_CANARY_ALLOWED_WITH_HUMAN")

r = validate_mode_transition("CANARY", "LIVE", False)
ok(r["allowed"] is False, "P21_1_CANARY_TO_LIVE_BLOCKED_WITHOUT_HUMAN")

r = validate_mode_transition("CANARY", "LIVE", True)
ok(r["allowed"] is True, "P21_1_CANARY_TO_LIVE_ALLOWED_WITH_HUMAN")

r = validate_mode_transition("LIVE", "CANARY", True)
ok(r["allowed"] is False, "P21_1_LIVE_TO_CANARY_NEEDS_ROLLBACK")
ok(r["reason"] == "ROLLBACK_CONTRACT_REQUIRED", "P21_1_ROLLBACK_REASON")

r = validate_mode_transition("MOCK", "LIVE", True)
ok(r["allowed"] is False, "P21_1_DIRECT_MOCK_TO_LIVE_BLOCKED")
ok(r["reason"] == "CANARY_REQUIRED_BEFORE_LIVE", "P21_1_CANARY_REQUIRED_REASON")

r = validate_mode_transition("UNKNOWN", "LIVE", True)
ok(r["allowed"] is False, "P21_1_UNKNOWN_MODE_BLOCKED")

r = validate_mode_transition("MOCK", "MOCK", False)
ok(r["allowed"] is True, "P21_1_SAME_MODE_NO_ELEVATION")

print("PHASE21_TASK1 = PASS")
