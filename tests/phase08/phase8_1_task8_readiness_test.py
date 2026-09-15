from copy import deepcopy
from datetime import datetime, timezone

from src.gates.executive_intelligence_readiness import (
    READINESS_STATES,
    AUTHORITY_STATES,
    evaluate_executive_readiness,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_808_READINESS_CONTRACT_PASS",
        READINESS_STATES == (
            "READY",
            "DEGRADED",
            "BLOCKED",
            "STALE",
            "UNKNOWN",
            "INCOMPLETE",
        )
        and AUTHORITY_STATES == (
            "VALID",
            "RESTRICTED",
            "MISSING",
            "UNKNOWN",
        ),
    )

    evaluated_at = datetime(
        2026,
        8,
        23,
        1,
        0,
        0,
        tzinfo=timezone.utc,
    )

    base = {
        "kpi_available": True,
        "health": "HEALTHY",
        "freshness": "FRESH",
        "evidence_exists": True,
        "lineage_status": "VALID",
        "authority_status": "VALID",
        "evaluated_at": evaluated_at,
    }

    # ---------------------------------------------------------
    # READY
    # ---------------------------------------------------------

    ready = evaluate_executive_readiness(**base)

    ok(
        "EI_808_READY_PASS",
        ready["readiness"] == "READY"
        and ready["reason"] == "READY_WITH_VALID_EXECUTIVE_DATA"
        and ready["evaluated_at"] == evaluated_at.isoformat(),
    )

    # ---------------------------------------------------------
    # BLOCKED - critical health
    # ---------------------------------------------------------

    critical = dict(base)
    critical["health"] = "CRITICAL"

    result = evaluate_executive_readiness(**critical)

    ok(
        "EI_808_BLOCKED_CRITICAL_PASS",
        result["readiness"] == "BLOCKED"
        and result["reason"] == "BLOCKED_HEALTH_CRITICAL",
    )

    # ---------------------------------------------------------
    # BLOCKED - missing authority
    # ---------------------------------------------------------

    authority_missing = dict(base)
    authority_missing["authority_status"] = "MISSING"

    result = evaluate_executive_readiness(**authority_missing)

    ok(
        "EI_808_BLOCKED_AUTHORITY_MISSING_PASS",
        result["readiness"] == "BLOCKED"
        and result["reason"] == "BLOCKED_AUTHORITY_MISSING",
    )

    # ---------------------------------------------------------
    # BLOCKED - unknown authority
    # ---------------------------------------------------------

    authority_unknown = dict(base)
    authority_unknown["authority_status"] = "UNKNOWN"

    result = evaluate_executive_readiness(**authority_unknown)

    ok(
        "EI_808_BLOCKED_AUTHORITY_UNKNOWN_PASS",
        result["readiness"] == "BLOCKED"
        and result["reason"] == "BLOCKED_AUTHORITY_UNKNOWN",
    )

    # ---------------------------------------------------------
    # BLOCKED - lineage mismatch
    # ---------------------------------------------------------

    lineage_mismatch = dict(base)
    lineage_mismatch["lineage_status"] = "MISMATCH"

    result = evaluate_executive_readiness(**lineage_mismatch)

    ok(
        "EI_808_BLOCKED_LINEAGE_MISMATCH_PASS",
        result["readiness"] == "BLOCKED"
        and result["reason"] == "BLOCKED_LINEAGE_MISMATCH",
    )

    # ---------------------------------------------------------
    # STALE - expired freshness
    # ---------------------------------------------------------

    expired = dict(base)
    expired["freshness"] = "EXPIRED"

    result = evaluate_executive_readiness(**expired)

    ok(
        "EI_808_STALE_EXPIRED_PASS",
        result["readiness"] == "STALE"
        and result["reason"] == "STALE_EVIDENCE_EXPIRED",
    )

    # ---------------------------------------------------------
    # UNKNOWN - health
    # ---------------------------------------------------------

    unknown_health = dict(base)
    unknown_health["health"] = "UNKNOWN"

    result = evaluate_executive_readiness(**unknown_health)

    ok(
        "EI_808_UNKNOWN_HEALTH_PASS",
        result["readiness"] == "UNKNOWN"
        and result["reason"] == "UNKNOWN_HEALTH",
    )

    # ---------------------------------------------------------
    # UNKNOWN - freshness
    # ---------------------------------------------------------

    unknown_freshness = dict(base)
    unknown_freshness["freshness"] = "UNKNOWN"

    result = evaluate_executive_readiness(**unknown_freshness)

    ok(
        "EI_808_UNKNOWN_FRESHNESS_PASS",
        result["readiness"] == "UNKNOWN"
        and result["reason"] == "UNKNOWN_FRESHNESS",
    )

    # ---------------------------------------------------------
    # UNKNOWN - lineage
    # ---------------------------------------------------------

    unknown_lineage = dict(base)
    unknown_lineage["lineage_status"] = "BROKEN"

    result = evaluate_executive_readiness(**unknown_lineage)

    ok(
        "EI_808_UNKNOWN_LINEAGE_PASS",
        result["readiness"] == "UNKNOWN"
        and result["reason"] == "UNKNOWN_LINEAGE",
    )

    # ---------------------------------------------------------
    # INCOMPLETE - KPI
    # ---------------------------------------------------------

    incomplete_kpi = dict(base)
    incomplete_kpi["kpi_available"] = False

    result = evaluate_executive_readiness(**incomplete_kpi)

    ok(
        "EI_808_INCOMPLETE_KPI_PASS",
        result["readiness"] == "INCOMPLETE"
        and result["reason"] == "INCOMPLETE_KPI",
    )

    # ---------------------------------------------------------
    # INCOMPLETE - Evidence
    # ---------------------------------------------------------

    incomplete_evidence = dict(base)
    incomplete_evidence["evidence_exists"] = False

    result = evaluate_executive_readiness(**incomplete_evidence)

    ok(
        "EI_808_INCOMPLETE_EVIDENCE_PASS",
        result["readiness"] == "INCOMPLETE"
        and result["reason"] == "INCOMPLETE_EVIDENCE",
    )

    # ---------------------------------------------------------
    # DEGRADED - warning health
    # ---------------------------------------------------------

    degraded_warning = dict(base)
    degraded_warning["health"] = "WARNING"

    result = evaluate_executive_readiness(**degraded_warning)

    ok(
        "EI_808_DEGRADED_WARNING_PASS",
        result["readiness"] == "DEGRADED"
        and result["reason"] == "DEGRADED_HEALTH_WARNING",
    )

    # ---------------------------------------------------------
    # DEGRADED - watch health
    # ---------------------------------------------------------

    degraded_watch = dict(base)
    degraded_watch["health"] = "WATCH"

    result = evaluate_executive_readiness(**degraded_watch)

    ok(
        "EI_808_DEGRADED_WATCH_PASS",
        result["readiness"] == "DEGRADED"
        and result["reason"] == "DEGRADED_HEALTH_WATCH",
    )

    # ---------------------------------------------------------
    # DEGRADED - stale freshness
    # ---------------------------------------------------------

    degraded_stale = dict(base)
    degraded_stale["freshness"] = "STALE"

    result = evaluate_executive_readiness(**degraded_stale)

    ok(
        "EI_808_DEGRADED_STALE_PASS",
        result["readiness"] == "DEGRADED"
        and result["reason"] == "DEGRADED_FRESHNESS_STALE",
    )

    # ---------------------------------------------------------
    # DEGRADED - restricted authority
    # ---------------------------------------------------------

    degraded_authority = dict(base)
    degraded_authority["authority_status"] = "RESTRICTED"

    result = evaluate_executive_readiness(**degraded_authority)

    ok(
        "EI_808_DEGRADED_AUTHORITY_PASS",
        result["readiness"] == "DEGRADED"
        and result["reason"] == "DEGRADED_AUTHORITY_RESTRICTED",
    )

    # ---------------------------------------------------------
    # BLOCKED precedence
    # critical > expired
    # ---------------------------------------------------------

    blocked_precedence = dict(base)
    blocked_precedence["health"] = "CRITICAL"
    blocked_precedence["freshness"] = "EXPIRED"

    result = evaluate_executive_readiness(**blocked_precedence)

    ok(
        "EI_808_BLOCKED_PRECEDENCE_PASS",
        result["readiness"] == "BLOCKED"
        and result["reason"] == "BLOCKED_HEALTH_CRITICAL",
    )

    # ---------------------------------------------------------
    # STALE precedence
    # expired > unknown health
    # ---------------------------------------------------------

    stale_precedence = dict(base)
    stale_precedence["health"] = "UNKNOWN"
    stale_precedence["freshness"] = "EXPIRED"

    result = evaluate_executive_readiness(**stale_precedence)

    ok(
        "EI_808_STALE_PRECEDENCE_PASS",
        result["readiness"] == "STALE"
        and result["reason"] == "STALE_EVIDENCE_EXPIRED",
    )

    # ---------------------------------------------------------
    # Authority BLOCKED precedence over incomplete KPI
    # ---------------------------------------------------------

    authority_precedence = dict(base)
    authority_precedence["kpi_available"] = False
    authority_precedence["authority_status"] = "UNKNOWN"

    result = evaluate_executive_readiness(**authority_precedence)

    ok(
        "EI_808_AUTHORITY_PRECEDENCE_PASS",
        result["readiness"] == "BLOCKED"
        and result["reason"] == "BLOCKED_AUTHORITY_UNKNOWN",
    )

    # ---------------------------------------------------------
    # Determinism
    # ---------------------------------------------------------

    result_a = evaluate_executive_readiness(**base)
    result_b = evaluate_executive_readiness(**base)

    ok(
        "EI_808_DETERMINISTIC_READINESS_PASS",
        result_a == result_b,
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable_input = deepcopy(base)
    original = deepcopy(immutable_input)

    evaluate_executive_readiness(**immutable_input)

    ok(
        "EI_808_INPUT_IMMUTABILITY_PASS",
        immutable_input == original,
    )

    # ---------------------------------------------------------
    # No READY promotion
    # ---------------------------------------------------------

    incomplete = dict(base)
    incomplete["lineage_status"] = "UNKNOWN"

    result = evaluate_executive_readiness(**incomplete)

    ok(
        "EI_808_NO_READY_PROMOTION_PASS",
        result["readiness"] == "UNKNOWN"
        and result["readiness"] != "READY",
    )

    print("EI_808_READINESS_GATE_PASS = True")


if __name__ == "__main__":
    main()
