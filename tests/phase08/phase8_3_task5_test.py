# -*- coding: utf-8 -*-
from executive_decision_risks import detect_decision_risks

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 5 RISK DETECTION ===")

context = {
    "performance_trend": "DECLINING",
    "funnel_state": "BOTTLENECK",
    "cost_state": "INEFFICIENT",
    "freshness_state": "STALE",
    "lineage_status": "BROKEN",
    "authority_status": "MISSING",
    "provider_health": "UNHEALTHY",
    "concentration_state": "HIGH",
    "evidence_conflict": True,
}

risks = detect_decision_risks(context)
types = {x["risk_type"] for x in risks}

required_types = {
    "PERFORMANCE_DECLINE",
    "FUNNEL_DEGRADATION",
    "COST_INEFFICIENCY",
    "STALE_EVIDENCE",
    "LINEAGE_BREAK",
    "AUTHORITY_MISSING",
    "PROVIDER_HEALTH",
    "CONCENTRATION",
    "CONFLICTING_EVIDENCE",
}

require(required_types.issubset(types), "EI_835_REQUIRED_RISK_TYPES")

levels = [x["risk_level"] for x in risks]
rank = {"CRITICAL": 5, "HIGH": 4, "MEDIUM": 3, "LOW": 2, "NONE": 1, "UNKNOWN": 0}
require(
    all(rank[levels[i]] >= rank[levels[i+1]] for i in range(len(levels)-1)),
    "EI_835_PRECEDENCE_ORDER",
)

lineage = next(x for x in risks if x["risk_type"] == "LINEAGE_BREAK")
require(lineage["risk_level"] == "CRITICAL", "EI_835_LINEAGE_CRITICAL")
require(lineage["action_authority"] == "NONE", "EI_835_NO_ACTION_AUTHORITY")

provider = next(x for x in risks if x["risk_type"] == "PROVIDER_HEALTH")
require(provider["risk_level"] in {"HIGH", "MEDIUM"}, "EI_835_PROVIDER_RISK")

safe = detect_decision_risks({
    "performance_trend": "STABLE",
    "funnel_state": "HEALTHY",
    "cost_state": "HEALTHY",
    "freshness_state": "FRESH",
    "lineage_status": "VALID",
    "authority_status": "KNOWN",
    "provider_health": "HEALTHY",
    "concentration_state": "LOW",
    "evidence_conflict": False,
})
require(safe == [], "EI_835_NO_FALSE_POSITIVE")

unknown = detect_decision_risks({
    "performance_trend": "UNKNOWN",
    "freshness_state": "UNKNOWN",
    "lineage_status": "UNKNOWN",
})
require(
    all(x["risk_level"] in {"UNKNOWN", "MEDIUM", "LOW"} for x in unknown),
    "EI_835_UNKNOWN_NOT_ESCALATED_TO_CRITICAL",
)

print("PHASE8_3_TASK5 = PASS")
