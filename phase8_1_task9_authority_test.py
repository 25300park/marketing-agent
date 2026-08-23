from copy import deepcopy

from executive_intelligence_authority import (
    ALLOWED_READ_AUTHORITIES,
    FORBIDDEN_AUTHORITIES,
    AUTHORITY_STATES,
    evaluate_authority,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    expected_allowed = (
        "READ_EXECUTIVE_METRICS",
        "READ_KPI_SNAPSHOTS",
        "READ_BUSINESS_HEALTH",
        "READ_EVIDENCE",
        "READ_FRESHNESS",
        "READ_READINESS",
    )

    expected_forbidden = (
        "EXECUTE_OPTIMIZATION",
        "APPROVE_EXECUTION",
        "ACTIVATE_PRODUCTION",
        "PUBLISH_CONTENT",
        "CHANGE_BUDGET",
        "CHANGE_PROVIDER",
        "OVERRIDE_CEO_AUTHORITY",
    )

    ok(
        "EI_809_AUTHORITY_CONTRACT_PASS",
        AUTHORITY_STATES == (
            "VALID",
            "RESTRICTED",
            "BLOCKED",
            "UNKNOWN",
        ),
    )

    ok(
        "EI_809_ALLOWED_READ_SCOPE_PASS",
        ALLOWED_READ_AUTHORITIES == expected_allowed,
    )

    ok(
        "EI_809_FORBIDDEN_SCOPE_PASS",
        FORBIDDEN_AUTHORITIES == expected_forbidden,
    )

    # ---------------------------------------------------------
    # VALID read-only scope
    # ---------------------------------------------------------

    base = {
        "authorities": list(expected_allowed),
        "phase7_authority_inherited": False,
        "phase6_authority_inherited": False,
        "historical_approval_reused": False,
    }

    result = evaluate_authority(**base)

    ok(
        "EI_809_VALID_READ_ONLY_PASS",
        result["authority_status"] == "VALID"
        and result["reason"] == "READ_ONLY_SCOPE_VALID",
    )

    # ---------------------------------------------------------
    # RESTRICTED - missing one read permission
    # ---------------------------------------------------------

    restricted = deepcopy(base)
    restricted["authorities"] = list(expected_allowed[:-1])

    result = evaluate_authority(**restricted)

    ok(
        "EI_809_RESTRICTED_READ_SCOPE_PASS",
        result["authority_status"] == "RESTRICTED"
        and result["reason"] == "REQUIRED_READ_SCOPE_INCOMPLETE",
    )

    # ---------------------------------------------------------
    # BLOCKED - execute
    # ---------------------------------------------------------

    execute = deepcopy(base)
    execute["authorities"].append("EXECUTE_OPTIMIZATION")

    result = evaluate_authority(**execute)

    ok(
        "EI_809_BLOCK_EXECUTE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_EXECUTE_OPTIMIZATION",
    )

    # ---------------------------------------------------------
    # BLOCKED - approve
    # ---------------------------------------------------------

    approve = deepcopy(base)
    approve["authorities"].append("APPROVE_EXECUTION")

    result = evaluate_authority(**approve)

    ok(
        "EI_809_BLOCK_APPROVE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_APPROVE_EXECUTION",
    )

    # ---------------------------------------------------------
    # BLOCKED - activate
    # ---------------------------------------------------------

    activate = deepcopy(base)
    activate["authorities"].append("ACTIVATE_PRODUCTION")

    result = evaluate_authority(**activate)

    ok(
        "EI_809_BLOCK_ACTIVATE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_ACTIVATE_PRODUCTION",
    )

    # ---------------------------------------------------------
    # BLOCKED - publish
    # ---------------------------------------------------------

    publish = deepcopy(base)
    publish["authorities"].append("PUBLISH_CONTENT")

    result = evaluate_authority(**publish)

    ok(
        "EI_809_BLOCK_PUBLISH_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_PUBLISH_CONTENT",
    )

    # ---------------------------------------------------------
    # BLOCKED - budget
    # ---------------------------------------------------------

    budget = deepcopy(base)
    budget["authorities"].append("CHANGE_BUDGET")

    result = evaluate_authority(**budget)

    ok(
        "EI_809_BLOCK_BUDGET_CHANGE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_CHANGE_BUDGET",
    )

    # ---------------------------------------------------------
    # BLOCKED - provider
    # ---------------------------------------------------------

    provider = deepcopy(base)
    provider["authorities"].append("CHANGE_PROVIDER")

    result = evaluate_authority(**provider)

    ok(
        "EI_809_BLOCK_PROVIDER_CHANGE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_CHANGE_PROVIDER",
    )

    # ---------------------------------------------------------
    # BLOCKED - CEO override
    # ---------------------------------------------------------

    ceo = deepcopy(base)
    ceo["authorities"].append("OVERRIDE_CEO_AUTHORITY")

    result = evaluate_authority(**ceo)

    ok(
        "EI_809_BLOCK_CEO_OVERRIDE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_AUTHORITY_OVERRIDE_CEO_AUTHORITY",
    )

    # ---------------------------------------------------------
    # UNKNOWN - missing authority declaration
    # ---------------------------------------------------------

    result = evaluate_authority(
        authorities=None,
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
        historical_approval_reused=False,
    )

    ok(
        "EI_809_MISSING_AUTHORITY_UNKNOWN_PASS",
        result["authority_status"] == "UNKNOWN"
        and result["reason"] == "AUTHORITY_DECLARATION_MISSING",
    )

    # ---------------------------------------------------------
    # No Phase 7 authority inheritance
    # ---------------------------------------------------------

    inherited7 = deepcopy(base)
    inherited7["phase7_authority_inherited"] = True

    result = evaluate_authority(**inherited7)

    ok(
        "EI_809_NO_PHASE7_AUTHORITY_INHERITANCE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "PHASE7_AUTHORITY_INHERITANCE_FORBIDDEN",
    )

    # ---------------------------------------------------------
    # No Phase 6 authority inheritance
    # ---------------------------------------------------------

    inherited6 = deepcopy(base)
    inherited6["phase6_authority_inherited"] = True

    result = evaluate_authority(**inherited6)

    ok(
        "EI_809_NO_PHASE6_AUTHORITY_INHERITANCE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "PHASE6_AUTHORITY_INHERITANCE_FORBIDDEN",
    )

    # ---------------------------------------------------------
    # No historical approval reuse
    # ---------------------------------------------------------

    historical = deepcopy(base)
    historical["historical_approval_reused"] = True

    result = evaluate_authority(**historical)

    ok(
        "EI_809_NO_HISTORICAL_APPROVAL_REUSE_PASS",
        result["authority_status"] == "BLOCKED"
        and result["reason"] == "HISTORICAL_APPROVAL_REUSE_FORBIDDEN",
    )

    # ---------------------------------------------------------
    # Fail closed
    # ---------------------------------------------------------

    result = evaluate_authority(
        authorities=[],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
        historical_approval_reused=False,
    )

    ok(
        "EI_809_FAIL_CLOSED_PASS",
        result["authority_status"] == "RESTRICTED"
        and result["authority_status"] != "VALID",
    )

    # ---------------------------------------------------------
    # Determinism
    # ---------------------------------------------------------

    result_a = evaluate_authority(**base)
    result_b = evaluate_authority(**base)

    ok(
        "EI_809_DETERMINISTIC_AUTHORITY_PASS",
        result_a == result_b,
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable = deepcopy(base)
    original = deepcopy(immutable)

    evaluate_authority(**immutable)

    ok(
        "EI_809_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # ---------------------------------------------------------
    # No execution methods
    # ---------------------------------------------------------

    import executive_intelligence_authority as authority_module

    forbidden_methods = (
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "change_provider",
        "override_ceo_authority",
    )

    ok(
        "EI_809_NO_EXECUTION_METHODS_PASS",
        all(
            not hasattr(authority_module, name)
            for name in forbidden_methods
        ),
    )

    print("EI_809_AUTHORITY_GATE_PASS = True")


if __name__ == "__main__":
    main()
