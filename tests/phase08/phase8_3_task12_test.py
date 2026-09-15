# -*- coding: utf-8 -*-
from executive_recommendation_confidence import calculate_recommendation_confidence

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 12 RECOMMENDATION CONFIDENCE ===")

high = calculate_recommendation_confidence(
    evidence_count=5,
    evidence_quality=0.95,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
require(0.0 <= high["score"] <= 1.0, "EI_8312_SCORE_BOUNDS")
require(high["classification"] == "HIGH", "EI_8312_HIGH")

medium = calculate_recommendation_confidence(
    evidence_count=3,
    evidence_quality=0.70,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
require(medium["classification"] == "MEDIUM", "EI_8312_MEDIUM")

low = calculate_recommendation_confidence(
    evidence_count=1,
    evidence_quality=0.40,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
require(low["classification"] == "LOW", "EI_8312_LOW")

unknown_missing = calculate_recommendation_confidence(
    evidence_count=0,
    evidence_quality=None,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
require(unknown_missing["classification"] == "UNKNOWN", "EI_8312_MISSING_UNKNOWN")
require(unknown_missing["score"] is None, "EI_8312_MISSING_SCORE_NONE")

unknown_lineage = calculate_recommendation_confidence(
    evidence_count=5,
    evidence_quality=0.95,
    lineage_status="BROKEN",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
require(unknown_lineage["classification"] == "UNKNOWN", "EI_8312_BROKEN_LINEAGE_UNKNOWN")

stale = calculate_recommendation_confidence(
    evidence_count=5,
    evidence_quality=0.95,
    lineage_status="VALID",
    freshness_state="STALE",
    conflict_state="CLEAR",
)
require(stale["classification"] in {"LOW", "MEDIUM"}, "EI_8312_STALE_DEGRADED")

conflict = calculate_recommendation_confidence(
    evidence_count=5,
    evidence_quality=0.95,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CONFLICT",
)
require(conflict["classification"] == "LOW", "EI_8312_CONFLICT_LOW")

repeat_a = calculate_recommendation_confidence(
    evidence_count=4,
    evidence_quality=0.80,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
repeat_b = calculate_recommendation_confidence(
    evidence_count=4,
    evidence_quality=0.80,
    lineage_status="VALID",
    freshness_state="FRESH",
    conflict_state="CLEAR",
)
require(repeat_a == repeat_b, "EI_8312_DETERMINISTIC")

require(repeat_a["execution_authority"] == "NONE", "EI_8312_NO_EXECUTION_AUTHORITY")
require(repeat_a["approval_authority"] == "NONE", "EI_8312_NO_APPROVAL_AUTHORITY")

print("PHASE8_3_TASK12 = PASS")
