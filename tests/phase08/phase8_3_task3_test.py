# -*- coding: utf-8 -*-
from executive_decision_trends import evaluate_decision_trend

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 3 TREND INTELLIGENCE ===")

improving = evaluate_decision_trend(
    [100, 110, 125],
    lineage_status="VALID",
    freshness_state="FRESH",
)
require(improving["state"] == "IMPROVING", "EI_833_IMPROVING")

stable = evaluate_decision_trend(
    [100, 101, 100],
    lineage_status="VALID",
    freshness_state="FRESH",
)
require(stable["state"] == "STABLE", "EI_833_STABLE")

declining = evaluate_decision_trend(
    [125, 110, 95],
    lineage_status="VALID",
    freshness_state="FRESH",
)
require(declining["state"] == "DECLINING", "EI_833_DECLINING")

volatile = evaluate_decision_trend(
    [100, 130, 90],
    lineage_status="VALID",
    freshness_state="FRESH",
)
require(volatile["state"] == "VOLATILE", "EI_833_VOLATILE")

incomplete = evaluate_decision_trend(
    [100],
    lineage_status="VALID",
    freshness_state="FRESH",
)
require(incomplete["state"] == "INCOMPLETE", "EI_833_INCOMPLETE")

unknown = evaluate_decision_trend(
    [100, 110, 120],
    lineage_status="BROKEN",
    freshness_state="FRESH",
)
require(unknown["state"] == "UNKNOWN", "EI_833_BROKEN_LINEAGE_UNKNOWN")

stale = evaluate_decision_trend(
    [100, 110, 120],
    lineage_status="VALID",
    freshness_state="STALE",
)
require(stale["state"] == "IMPROVING", "EI_833_STALE_TREND_VALUE")
require(stale["freshness_state"] == "STALE", "EI_833_STALE_PRESERVED")

zero_stable = evaluate_decision_trend(
    [0, 0, 0],
    lineage_status="VALID",
    freshness_state="FRESH",
)
require(zero_stable["state"] == "STABLE", "EI_833_ZERO_NOT_MISSING")

require(improving["point_count"] == 3, "EI_833_POINT_COUNT")
require(improving["delta"] == 25, "EI_833_DELTA")

print("PHASE8_3_TASK3 = PASS")
