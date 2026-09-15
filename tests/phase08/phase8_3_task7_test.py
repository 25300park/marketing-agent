# -*- coding: utf-8 -*-
from executive_decision_thresholds import evaluate_threshold

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 7 POLICY THRESHOLD EVALUATION ===")

base = {
    "threshold_id": "TH-1",
    "threshold_type": "PERFORMANCE_REVIEW",
    "scope": "CAMPAIGN",
    "value": 80,
    "comparison": "LT",
    "policy_version": "POLICY/v1",
    "effective_from": "2026-08-01T00:00:00+00:00",
    "effective_to": None,
}

hit = evaluate_threshold(70, base)
require(hit["state"] == "TRIGGERED", "EI_837_LT_TRIGGERED")
require(hit["policy_version"] == "POLICY/v1", "EI_837_POLICY_VERSION_BOUND")

not_hit = evaluate_threshold(90, base)
require(not_hit["state"] == "NOT_TRIGGERED", "EI_837_LT_NOT_TRIGGERED")

gte = dict(base, threshold_id="TH-2", comparison="GTE", value=50)
require(
    evaluate_threshold(50, gte)["state"] == "TRIGGERED",
    "EI_837_GTE_TRIGGERED",
)

eq = dict(base, threshold_id="TH-3", comparison="EQ", value=100)
require(
    evaluate_threshold(100, eq)["state"] == "TRIGGERED",
    "EI_837_EQ_TRIGGERED",
)

missing = evaluate_threshold(100, None)
require(missing["state"] == "UNKNOWN", "EI_837_MISSING_THRESHOLD_UNKNOWN")
require(missing["threshold_id"] is None, "EI_837_NO_SYNTHETIC_THRESHOLD")

incomplete = evaluate_threshold(None, base)
require(incomplete["state"] == "INCOMPLETE", "EI_837_MISSING_VALUE_INCOMPLETE")

original = dict(base)
_ = evaluate_threshold(70, original)
require(original == base, "EI_837_INPUT_IMMUTABLE")

try:
    evaluate_threshold(70, dict(base, comparison="FORCE"))
except ValueError:
    require(True, "EI_837_INVALID_COMPARISON_REJECTED")
else:
    raise AssertionError("EI_837_INVALID_COMPARISON_REJECTED")

print("PHASE8_3_TASK7 = PASS")
