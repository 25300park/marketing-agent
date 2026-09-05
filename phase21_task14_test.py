from phase21_budget_rate import (
    PHASE21_BUDGET_RATE_VERSION,
    build_budget_rate_policy,
    evaluate_budget_rate_policy,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 14 BUDGET / RATE SAFETY ===")

ok(
    PHASE21_BUDGET_RATE_VERSION == "PHASE21_BUDGET_RATE/v1",
    "P21_14_VERSION",
)

policy = build_budget_rate_policy(
    budget_ceiling=100.0,
    rate_ceiling=5,
    window_seconds=60,
    evidence_refs=["EV-BUDGET-1"],
    policy_version="P21-BUDGET/v1",
)

ok(policy["budget_ceiling"] == 100.0, "P21_14_BUDGET_CEILING")
ok(policy["rate_ceiling"] == 5, "P21_14_RATE_CEILING")
ok(len(policy["fingerprint"]) == 64, "P21_14_FINGERPRINT_SHA256")

allowed = evaluate_budget_rate_policy(
    policy,
    requested_cost=50.0,
    attempts_in_window=2,
)
ok(allowed["allowed"] is True, "P21_14_ALLOWED")
ok(allowed["reason"] == "BUDGET_RATE_POLICY_VALID", "P21_14_ALLOWED_REASON")
ok(allowed["execution_authority"] == "NONE", "P21_14_NO_EXECUTION_AUTHORITY")

budget_block = evaluate_budget_rate_policy(
    policy,
    requested_cost=150.0,
    attempts_in_window=2,
)
ok(budget_block["allowed"] is False, "P21_14_BUDGET_BLOCKED")
ok(budget_block["reason"] == "BUDGET_CEILING_EXCEEDED", "P21_14_BUDGET_REASON")

rate_block = evaluate_budget_rate_policy(
    policy,
    requested_cost=50.0,
    attempts_in_window=5,
)
ok(rate_block["allowed"] is False, "P21_14_RATE_BLOCKED")
ok(rate_block["reason"] == "RATE_CEILING_REACHED", "P21_14_RATE_REASON")

for kwargs, marker in [
    ({"budget_ceiling": 0}, "P21_14_ZERO_BUDGET_REJECTED"),
    ({"rate_ceiling": 0}, "P21_14_ZERO_RATE_REJECTED"),
    ({"window_seconds": 0}, "P21_14_ZERO_WINDOW_REJECTED"),
    ({"evidence_refs": []}, "P21_14_EVIDENCE_REQUIRED"),
]:
    base = dict(
        budget_ceiling=100.0,
        rate_ceiling=5,
        window_seconds=60,
        evidence_refs=["EV-BUDGET-2"],
        policy_version="P21-BUDGET/v1",
    )
    base.update(kwargs)
    try:
        build_budget_rate_policy(**base)
    except ValueError:
        print(marker, "= PASS")
    else:
        raise AssertionError(marker)

tampered = dict(policy)
tampered["budget_ceiling"] = 9999.0
tampered_result = evaluate_budget_rate_policy(
    tampered,
    requested_cost=50.0,
    attempts_in_window=1,
)
ok(tampered_result["allowed"] is False, "P21_14_TAMPER_BLOCKED")
ok(
    tampered_result["reason"] == "BUDGET_RATE_FINGERPRINT_MISMATCH",
    "P21_14_TAMPER_REASON",
)

for forbidden in (
    "raise_budget",
    "increase_budget",
    "execute_spend",
    "provider_change",
    "model_change",
):
    ok(forbidden not in policy, f"P21_14_NO_{forbidden.upper()}_FIELD")

repeat = build_budget_rate_policy(
    budget_ceiling=100.0,
    rate_ceiling=5,
    window_seconds=60,
    evidence_refs=["EV-BUDGET-1"],
    policy_version="P21-BUDGET/v1",
)
ok(repeat["fingerprint"] == policy["fingerprint"], "P21_14_DETERMINISTIC")

print("PHASE21_TASK14 = PASS")
