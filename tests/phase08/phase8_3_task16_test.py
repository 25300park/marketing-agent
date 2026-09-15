# -*- coding: utf-8 -*-
from src.foundations.executive_decision_read_model import (
    build_executive_decision_summary,
    list_decisions_requiring_review,
    build_risk_summary,
    build_opportunity_summary,
    build_readiness_distribution,
)

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 16 EXECUTIVE DECISION READ MODEL ===")

decisions = [
    {
        "decision_id": "DEC-2",
        "recommendation_state": "MONITOR",
        "priority": "LOW",
        "readiness": "DEGRADED",
        "risk_level": "LOW",
        "opportunity_level": "MEDIUM",
    },
    {
        "decision_id": "DEC-1",
        "recommendation_state": "REVIEW",
        "priority": "HIGH",
        "readiness": "READY",
        "risk_level": "HIGH",
        "opportunity_level": "LOW",
    },
    {
        "decision_id": "DEC-3",
        "recommendation_state": "BLOCKED",
        "priority": "CRITICAL",
        "readiness": "BLOCKED",
        "risk_level": "CRITICAL",
        "opportunity_level": "UNKNOWN",
    },
]

summary = build_executive_decision_summary(decisions)
require(summary["total_decisions"] == 3, "EI_8316_TOTAL")
require(summary["review_required"] == 2, "EI_8316_REVIEW_REQUIRED")
require(summary["blocked"] == 1, "EI_8316_BLOCKED_COUNT")
require(summary["execution_authority"] == "NONE", "EI_8316_NO_EXECUTION_AUTHORITY")

review = list_decisions_requiring_review(decisions)
require(
    [x["decision_id"] for x in review] == ["DEC-3", "DEC-1"],
    "EI_8316_PRIORITY_ORDER",
)

risk = build_risk_summary(decisions)
require(risk["CRITICAL"] == 1, "EI_8316_RISK_CRITICAL")
require(risk["HIGH"] == 1, "EI_8316_RISK_HIGH")
require(risk["LOW"] == 1, "EI_8316_RISK_LOW")

opp = build_opportunity_summary(decisions)
require(opp["MEDIUM"] == 1, "EI_8316_OPPORTUNITY_MEDIUM")
require(opp["LOW"] == 1, "EI_8316_OPPORTUNITY_LOW")
require(opp["UNKNOWN"] == 1, "EI_8316_OPPORTUNITY_UNKNOWN")

readiness = build_readiness_distribution(decisions)
require(readiness["READY"] == 1, "EI_8316_READINESS_READY")
require(readiness["DEGRADED"] == 1, "EI_8316_READINESS_DEGRADED")
require(readiness["BLOCKED"] == 1, "EI_8316_READINESS_BLOCKED")

# Copy isolation and upstream immutability.
original = [dict(x) for x in decisions]
review[0]["priority"] = "LOW"
review2 = list_decisions_requiring_review(decisions)
require(review2[0]["priority"] == "CRITICAL", "EI_8316_COPY_ISOLATION")
require(decisions == original, "EI_8316_UPSTREAM_IMMUTABLE")

repeat_a = build_executive_decision_summary(decisions)
repeat_b = build_executive_decision_summary(list(reversed(decisions)))
require(repeat_a == repeat_b, "EI_8316_DETERMINISTIC_AGGREGATION")

print("PHASE8_3_TASK16 = PASS")
