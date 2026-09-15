# -*- coding: utf-8 -*-
from executive_recommendation import build_executive_recommendation

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 10 RECOMMENDATION PROJECTION ===")

review = build_executive_recommendation({
    "readiness": "READY",
    "evidence_complete": True,
    "risk_level": "HIGH",
    "opportunity_level": "MEDIUM",
    "decision_type": "PERFORMANCE_REVIEW",
})
require(review["recommendation_state"] == "REVIEW", "EI_8310_REVIEW")
require(review["action_authority"] == "NONE", "EI_8310_NO_ACTION_AUTHORITY")

monitor = build_executive_recommendation({
    "readiness": "DEGRADED",
    "evidence_complete": True,
    "risk_level": "LOW",
    "opportunity_level": "LOW",
    "decision_type": "CONTENT_REVIEW",
})
require(monitor["recommendation_state"] == "MONITOR", "EI_8310_MONITOR")

defer = build_executive_recommendation({
    "readiness": "STALE",
    "evidence_complete": True,
    "risk_level": "MEDIUM",
    "opportunity_level": "MEDIUM",
    "decision_type": "COST_REVIEW",
})
require(defer["recommendation_state"] == "DEFER", "EI_8310_DEFER")

blocked = build_executive_recommendation({
    "readiness": "BLOCKED",
    "evidence_complete": True,
    "risk_level": "CRITICAL",
    "opportunity_level": "LOW",
    "decision_type": "RISK_REVIEW",
})
require(blocked["recommendation_state"] == "BLOCKED", "EI_8310_BLOCKED")

insufficient = build_executive_recommendation({
    "readiness": "INCOMPLETE",
    "evidence_complete": False,
    "risk_level": "UNKNOWN",
    "opportunity_level": "UNKNOWN",
    "decision_type": "DATA_QUALITY_REVIEW",
})
require(
    insufficient["recommendation_state"] == "INSUFFICIENT_EVIDENCE",
    "EI_8310_INSUFFICIENT_EVIDENCE",
)

for item in [review, monitor, defer, blocked, insufficient]:
    text = (item["recommended_human_action"] or "").lower()
    require("publish now" not in text, "EI_8310_NO_PUBLISH_COMMAND")
    require("activate provider" not in text, "EI_8310_NO_PROVIDER_COMMAND")
    require("spend php" not in text, "EI_8310_NO_SPEND_COMMAND")
    require(item["approval_authority"] == "NONE", "EI_8310_NO_APPROVAL_AUTHORITY")

print("PHASE8_3_TASK10 = PASS")
