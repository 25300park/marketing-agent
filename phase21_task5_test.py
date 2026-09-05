from phase21_canary_policy import (
    PHASE21_CANARY_POLICY_VERSION,
    build_canary_policy,
    evaluate_canary_request,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 5 CANARY POLICY ===")

ok(
    PHASE21_CANARY_POLICY_VERSION == "PHASE21_CANARY_POLICY/v1",
    "P21_5_VERSION",
)

policy = build_canary_policy(
    max_attempts=3,
    allowed_channels=["FACEBOOK"],
    allowed_scope_ids=["CMP-1"],
    start_at="2026-08-27T09:00:00+09:00",
    end_at="2026-08-27T10:00:00+09:00",
    rate_limit=2,
    budget_ceiling=100.0,
    auto_promote_to_live=False,
    evidence_refs=["EV-CANARY-1"],
)

ok(policy["auto_promote_to_live"] is False, "P21_5_NO_AUTO_PROMOTION")
ok(len(policy["fingerprint"]) == 64, "P21_5_FINGERPRINT_SHA256")

valid = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(valid["allowed"] is True, "P21_5_VALID_ALLOWED")
ok(valid["reason"] == "CANARY_POLICY_VALID", "P21_5_VALID_REASON")

too_many = evaluate_canary_request(
    policy,
    attempt_count=3,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(too_many["allowed"] is False, "P21_5_ATTEMPT_LIMIT_BLOCKED")
ok(too_many["reason"] == "MAX_ATTEMPTS_REACHED", "P21_5_ATTEMPT_LIMIT_REASON")

rate_block = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=2,
    requested_cost=20.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(rate_block["allowed"] is False, "P21_5_RATE_LIMIT_BLOCKED")
ok(rate_block["reason"] == "RATE_LIMIT_REACHED", "P21_5_RATE_LIMIT_REASON")

budget_block = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=150.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(budget_block["allowed"] is False, "P21_5_BUDGET_BLOCKED")
ok(budget_block["reason"] == "BUDGET_CEILING_EXCEEDED", "P21_5_BUDGET_REASON")

before = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T08:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(before["allowed"] is False, "P21_5_BEFORE_WINDOW_BLOCKED")

after = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T10:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(after["allowed"] is False, "P21_5_AFTER_WINDOW_BLOCKED")

wrong_channel = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="INSTAGRAM",
    requested_scope="CMP-1",
)
ok(wrong_channel["allowed"] is False, "P21_5_CHANNEL_BLOCKED")

wrong_scope = evaluate_canary_request(
    policy,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-2",
)
ok(wrong_scope["allowed"] is False, "P21_5_SCOPE_BLOCKED")

try:
    build_canary_policy(
        max_attempts=3,
        allowed_channels=["FACEBOOK"],
        allowed_scope_ids=["CMP-1"],
        start_at="2026-08-27T09:00:00+09:00",
        end_at="2026-08-27T10:00:00+09:00",
        rate_limit=2,
        budget_ceiling=100.0,
        auto_promote_to_live=True,
        evidence_refs=["EV-CANARY-2"],
    )
except ValueError:
    pass
else:
    raise AssertionError("P21_5_AUTO_PROMOTE_REJECTED")
print("P21_5_AUTO_PROMOTE_REJECTED = PASS")

for kwargs, marker in [
    ({"max_attempts": 0}, "P21_5_ZERO_MAX_ATTEMPTS_REJECTED"),
    ({"rate_limit": 0}, "P21_5_ZERO_RATE_LIMIT_REJECTED"),
    ({"budget_ceiling": 0}, "P21_5_ZERO_BUDGET_REJECTED"),
]:
    base = dict(
        max_attempts=3,
        allowed_channels=["FACEBOOK"],
        allowed_scope_ids=["CMP-1"],
        start_at="2026-08-27T09:00:00+09:00",
        end_at="2026-08-27T10:00:00+09:00",
        rate_limit=2,
        budget_ceiling=100.0,
        auto_promote_to_live=False,
        evidence_refs=["EV-CANARY-3"],
    )
    base.update(kwargs)
    try:
        build_canary_policy(**base)
    except ValueError:
        print(marker, "= PASS")
    else:
        raise AssertionError(marker)

tampered = dict(policy)
tampered["max_attempts"] = 999
tampered_result = evaluate_canary_request(
    tampered,
    attempt_count=1,
    attempts_in_window=1,
    requested_cost=20.0,
    now_iso="2026-08-27T09:30:00+09:00",
    requested_channel="FACEBOOK",
    requested_scope="CMP-1",
)
ok(tampered_result["allowed"] is False, "P21_5_TAMPER_BLOCKED")
ok(tampered_result["reason"] == "CANARY_POLICY_FINGERPRINT_MISMATCH", "P21_5_TAMPER_REASON")

repeat = build_canary_policy(
    max_attempts=3,
    allowed_channels=["FACEBOOK"],
    allowed_scope_ids=["CMP-1"],
    start_at="2026-08-27T09:00:00+09:00",
    end_at="2026-08-27T10:00:00+09:00",
    rate_limit=2,
    budget_ceiling=100.0,
    auto_promote_to_live=False,
    evidence_refs=["EV-CANARY-1"],
)
ok(repeat["fingerprint"] == policy["fingerprint"], "P21_5_DETERMINISTIC")

print("PHASE21_TASK5 = PASS")
