# -*- coding: utf-8 -*-
from executive_recommendation_priority import classify_recommendation_priority

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 11 RECOMMENDATION PRIORITY ===")

critical = classify_recommendation_priority(
    risk_level="CRITICAL",
    readiness="BLOCKED",
    human_action_required=True,
    evidence_fresh=True,
)
require(critical == "CRITICAL", "EI_8311_CRITICAL")

high = classify_recommendation_priority(
    risk_level="HIGH",
    readiness="READY",
    human_action_required=True,
    evidence_fresh=True,
)
require(high == "HIGH", "EI_8311_HIGH")

medium = classify_recommendation_priority(
    risk_level="MEDIUM",
    readiness="DEGRADED",
    human_action_required=True,
    evidence_fresh=True,
)
require(medium == "MEDIUM", "EI_8311_MEDIUM")

low = classify_recommendation_priority(
    risk_level="LOW",
    readiness="READY",
    human_action_required=False,
    evidence_fresh=True,
)
require(low == "LOW", "EI_8311_LOW")

info = classify_recommendation_priority(
    risk_level="NONE",
    readiness="READY",
    human_action_required=False,
    evidence_fresh=True,
)
require(info == "INFO", "EI_8311_INFO")

blocked_high = classify_recommendation_priority(
    risk_level="HIGH",
    readiness="BLOCKED",
    human_action_required=True,
    evidence_fresh=True,
)
require(blocked_high == "HIGH", "EI_8311_BLOCKED_NOT_DOWNGRADED")

stale = classify_recommendation_priority(
    risk_level="MEDIUM",
    readiness="STALE",
    human_action_required=True,
    evidence_fresh=False,
)
require(stale == "MEDIUM", "EI_8311_STALE_PRIORITY_PRESERVED")

result = classify_recommendation_priority(
    risk_level="HIGH",
    readiness="READY",
    human_action_required=True,
    evidence_fresh=True,
    include_meta=True,
)
require(result["priority"] == "HIGH", "EI_8311_META_PRIORITY")
require(result["execution_authority"] == "NONE", "EI_8311_NO_EXECUTION_AUTHORITY")
require(result["approval_authority"] == "NONE", "EI_8311_NO_APPROVAL_AUTHORITY")

print("PHASE8_3_TASK11 = PASS")
