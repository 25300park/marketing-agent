# -*- coding: utf-8 -*-
"""Phase 8-3 Executive Decision Intelligence core contracts.

Read-only/advisory definitions only. This module grants no execution,
approval, publishing, budget, campaign, or provider mutation authority.
"""

EXECUTIVE_DECISION_INTELLIGENCE_VERSION = "EXECUTIVE_DECISION_INTELLIGENCE/v1"

SCOPE_TYPES = (
    "PORTFOLIO",
    "CAMPAIGN",
    "CHANNEL",
    "CONTENT",
    "FUNNEL",
    "COST",
    "PROVIDER",
)

DECISION_TYPES = (
    "PERFORMANCE_REVIEW",
    "FUNNEL_REVIEW",
    "COST_REVIEW",
    "CHANNEL_REVIEW",
    "CONTENT_REVIEW",
    "RISK_REVIEW",
    "OPPORTUNITY_REVIEW",
    "DATA_QUALITY_REVIEW",
    "AUTHORITY_REVIEW",
    "PROVIDER_REVIEW",
)

SIGNAL_STATES = (
    "POSITIVE",
    "NEGATIVE",
    "NEUTRAL",
    "UNKNOWN",
    "INCOMPLETE",
)

TREND_STATES = (
    "IMPROVING",
    "STABLE",
    "DECLINING",
    "VOLATILE",
    "UNKNOWN",
    "INCOMPLETE",
)

RELATIONSHIP_TYPES = (
    "SUPPORTS",
    "CONTRADICTS",
    "CORRELATED",
    "DEPENDENT",
    "UNKNOWN",
)

RISK_LEVELS = (
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW",
    "NONE",
    "UNKNOWN",
)

OPPORTUNITY_LEVELS = (
    "HIGH",
    "MEDIUM",
    "LOW",
    "NONE",
    "UNKNOWN",
)

READINESS_STATES = (
    "READY",
    "DEGRADED",
    "BLOCKED",
    "STALE",
    "UNKNOWN",
    "INCOMPLETE",
)

RECOMMENDATION_STATES = (
    "REVIEW",
    "MONITOR",
    "DEFER",
    "BLOCKED",
    "INSUFFICIENT_EVIDENCE",
)

PRIORITY_LEVELS = (
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW",
    "INFO",
)

CONFIDENCE_LEVELS = (
    "HIGH",
    "MEDIUM",
    "LOW",
    "UNKNOWN",
)

def validate_enum(value, allowed, *, field_name="value"):
    normalized = str(value or "").strip().upper()
    if normalized not in allowed:
        raise ValueError(
            f"{field_name}_INVALID: {normalized!r}; allowed={tuple(allowed)!r}"
        )
    return normalized
