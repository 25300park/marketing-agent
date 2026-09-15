# -*- coding: utf-8 -*-
"""Phase 8-3 bounded advisory opportunity detection."""

from src.foundations.executive_decision_contracts import OPPORTUNITY_LEVELS


def _item(opportunity_type, level, reason, action):
    level = str(level).upper()
    if level not in OPPORTUNITY_LEVELS:
        raise ValueError("opportunity_level_invalid")
    return {
        "opportunity_type": opportunity_type,
        "opportunity_level": level,
        "reason": reason,
        "recommended_human_action": action,
        "action_authority": "NONE",
    }


def detect_decision_opportunities(context):
    c = dict(context or {})
    items = []

    performance = str(c.get("performance_state") or "UNKNOWN").upper()
    if performance in {"WATCH", "DECLINING", "DEGRADED"}:
        items.append(_item(
            "PERFORMANCE_IMPROVEMENT",
            "MEDIUM",
            "Performance evidence suggests a review opportunity.",
            "Review performance drivers and supporting evidence.",
        ))

    funnel = str(c.get("funnel_state") or "UNKNOWN").upper()
    if funnel in {"WATCH", "BOTTLENECK", "DEGRADED"}:
        items.append(_item(
            "FUNNEL_IMPROVEMENT",
            "MEDIUM",
            "Funnel evidence suggests a review opportunity.",
            "Review funnel stages and supporting conversion evidence.",
        ))

    cost = str(c.get("cost_state") or "UNKNOWN").upper()
    if cost in {"INEFFICIENT", "WARNING", "DEGRADED"}:
        items.append(_item(
            "COST_EFFICIENCY",
            "MEDIUM",
            "Cost evidence suggests an efficiency review.",
            "Review cost efficiency and comparable internal evidence.",
        ))

    channel = str(c.get("channel_state") or "UNKNOWN").upper()
    if channel in {"UNDERPERFORMING", "WATCH", "DEGRADED"}:
        items.append(_item(
            "CHANNEL_REALLOCATION_REVIEW",
            "MEDIUM",
            "Channel evidence suggests a human allocation review.",
            "Review channel contribution before any resource decision.",
        ))

    content = str(c.get("content_state") or "UNKNOWN").upper()
    if content in {"WEAK", "WATCH", "DEGRADED"}:
        items.append(_item(
            "CONTENT_REVIEW",
            "LOW",
            "Content evidence suggests a creative/content review.",
            "Review content quality and historical evidence.",
        ))

    if bool(c.get("provider_alternative_available")):
        items.append(_item(
            "PROVIDER_ALTERNATIVE_REVIEW",
            "LOW",
            "Alternative provider evidence is available for comparison.",
            "Review provider alternatives without changing provider state.",
        ))

    quality = str(c.get("data_quality_state") or "UNKNOWN").upper()
    if quality in {"DEGRADED", "POOR", "INCOMPLETE"}:
        items.append(_item(
            "DATA_QUALITY_IMPROVEMENT",
            "MEDIUM",
            "Data quality can be improved before stronger decisions.",
            "Review missing, stale, or conflicting evidence.",
        ))

    if not items:
        unknown_states = [
            str(c.get(k) or "UNKNOWN").upper()
            for k in ("performance_state", "funnel_state", "cost_state")
        ]
        if all(x == "UNKNOWN" for x in unknown_states):
            return []

    order = {"HIGH": 4, "MEDIUM": 3, "LOW": 2, "NONE": 1, "UNKNOWN": 0}
    items.sort(key=lambda x: (-order[x["opportunity_level"]], x["opportunity_type"]))
    return [dict(x) for x in items]
