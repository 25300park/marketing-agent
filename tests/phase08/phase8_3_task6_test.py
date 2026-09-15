# -*- coding: utf-8 -*-
from executive_decision_opportunities import detect_decision_opportunities

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 6 OPPORTUNITY DETECTION ===")

context = {
    "performance_state": "WATCH",
    "funnel_state": "WATCH",
    "cost_state": "INEFFICIENT",
    "channel_state": "UNDERPERFORMING",
    "content_state": "WEAK",
    "provider_alternative_available": True,
    "data_quality_state": "DEGRADED",
}

items = detect_decision_opportunities(context)
types = {x["opportunity_type"] for x in items}

expected = {
    "PERFORMANCE_IMPROVEMENT",
    "FUNNEL_IMPROVEMENT",
    "COST_EFFICIENCY",
    "CHANNEL_REALLOCATION_REVIEW",
    "CONTENT_REVIEW",
    "PROVIDER_ALTERNATIVE_REVIEW",
    "DATA_QUALITY_IMPROVEMENT",
}
require(expected.issubset(types), "EI_836_REQUIRED_OPPORTUNITY_TYPES")

require(
    all(x["action_authority"] == "NONE" for x in items),
    "EI_836_NO_ACTION_AUTHORITY",
)

for item in items:
    text = (item.get("recommended_human_action") or "").lower()
    require("spend php" not in text, "EI_836_NO_EXACT_SPEND_COMMAND")
    require("publish now" not in text, "EI_836_NO_PUBLISH_COMMAND")
    require("activate provider" not in text, "EI_836_NO_PROVIDER_ACTIVATION_COMMAND")

safe = detect_decision_opportunities({
    "performance_state": "HEALTHY",
    "funnel_state": "HEALTHY",
    "cost_state": "HEALTHY",
    "channel_state": "HEALTHY",
    "content_state": "HEALTHY",
    "provider_alternative_available": False,
    "data_quality_state": "HEALTHY",
})
require(safe == [], "EI_836_NO_FALSE_POSITIVE")

unknown = detect_decision_opportunities({
    "performance_state": "UNKNOWN",
    "funnel_state": "UNKNOWN",
    "cost_state": "UNKNOWN",
})
require(
    all(x["opportunity_level"] in {"UNKNOWN", "LOW", "MEDIUM"} for x in unknown),
    "EI_836_UNKNOWN_NOT_HIGH",
)

print("PHASE8_3_TASK6 = PASS")
