from copy import deepcopy

from executive_intelligence_health import (
    HEALTH_STATES,
    evaluate_business_health,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_807_HEALTH_CONTRACT_PASS",
        HEALTH_STATES == (
            "HEALTHY",
            "WATCH",
            "WARNING",
            "CRITICAL",
            "UNKNOWN",
        ),
    )

    base = {
        "metric_status": "VALID",
        "freshness": "FRESH",
        "lineage_status": "VALID",
        "evidence_exists": True,
        "confidence": 0.95,
        "quality": "VALID",
    }

    ok(
        "EI_807_HEALTHY_PASS",
        evaluate_business_health(**base) == "HEALTHY",
    )

    watch_confidence = dict(base)
    watch_confidence["confidence"] = 0.70

    ok(
        "EI_807_WATCH_CONFIDENCE_PASS",
        evaluate_business_health(**watch_confidence) == "WATCH",
    )

    watch_partial = dict(base)
    watch_partial["quality"] = "PARTIAL"

    ok(
        "EI_807_WATCH_PARTIAL_PASS",
        evaluate_business_health(**watch_partial) == "WATCH",
    )

    warning_confidence = dict(base)
    warning_confidence["confidence"] = 0.30

    ok(
        "EI_807_WARNING_CONFIDENCE_PASS",
        evaluate_business_health(**warning_confidence) == "WARNING",
    )

    expired = dict(base)
    expired["freshness"] = "EXPIRED"

    ok(
        "EI_807_EXPIRED_WARNING_PASS",
        evaluate_business_health(**expired) == "WARNING",
    )

    critical = dict(base)
    critical["quality"] = "INVALID"

    ok(
        "EI_807_CRITICAL_INVALID_PASS",
        evaluate_business_health(**critical) == "CRITICAL",
    )

    missing_evidence = dict(base)
    missing_evidence["evidence_exists"] = False

    ok(
        "EI_807_UNKNOWN_EVIDENCE_PASS",
        evaluate_business_health(**missing_evidence) == "UNKNOWN",
    )

    broken_lineage = dict(base)
    broken_lineage["lineage_status"] = "BROKEN"

    ok(
        "EI_807_UNKNOWN_LINEAGE_PASS",
        evaluate_business_health(**broken_lineage) == "UNKNOWN",
    )

    unknown_freshness = dict(base)
    unknown_freshness["freshness"] = "UNKNOWN"

    ok(
        "EI_807_UNKNOWN_FRESHNESS_PASS",
        evaluate_business_health(**unknown_freshness) == "UNKNOWN",
    )

    unknown_metric = dict(base)
    unknown_metric["metric_status"] = "UNKNOWN"

    ok(
        "EI_807_UNKNOWN_METRIC_PASS",
        evaluate_business_health(**unknown_metric) == "UNKNOWN",
    )

    precedence = dict(base)
    precedence["quality"] = "INVALID"
    precedence["lineage_status"] = "BROKEN"

    ok(
        "EI_807_UNKNOWN_PRECEDENCE_PASS",
        evaluate_business_health(**precedence) == "UNKNOWN",
    )

    exact_080 = dict(base)
    exact_080["confidence"] = 0.80

    below_080 = dict(base)
    below_080["confidence"] = 0.799

    ok(
        "EI_807_EXACT_080_BOUNDARY_PASS",
        evaluate_business_health(**exact_080) == "HEALTHY"
        and evaluate_business_health(**below_080) == "WATCH",
    )

    exact_050 = dict(base)
    exact_050["confidence"] = 0.50

    below_050 = dict(base)
    below_050["confidence"] = 0.499

    ok(
        "EI_807_EXACT_050_BOUNDARY_PASS",
        evaluate_business_health(**exact_050) == "WATCH"
        and evaluate_business_health(**below_050) == "WARNING",
    )

    result_a = evaluate_business_health(**base)
    result_b = evaluate_business_health(**base)

    ok(
        "EI_807_DETERMINISTIC_HEALTH_PASS",
        result_a == result_b == "HEALTHY",
    )

    immutable_input = deepcopy(base)
    original = deepcopy(immutable_input)

    evaluate_business_health(**immutable_input)

    ok(
        "EI_807_INPUT_IMMUTABILITY_PASS",
        immutable_input == original,
    )

    incomplete = dict(base)
    incomplete["freshness"] = "UNKNOWN"
    incomplete["confidence"] = 1.0

    ok(
        "EI_807_NO_HEALTHY_PROMOTION_PASS",
        evaluate_business_health(**incomplete) == "UNKNOWN",
    )

    print("EI_807_HEALTH_GATE_PASS = True")


if __name__ == "__main__":
    main()
