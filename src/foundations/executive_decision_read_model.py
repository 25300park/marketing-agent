# -*- coding: utf-8 -*-
"""Phase 8-3 deterministic, read-only executive decision read model."""

from copy import deepcopy

_PRIORITY_RANK = {
    "CRITICAL": 5,
    "HIGH": 4,
    "MEDIUM": 3,
    "LOW": 2,
    "INFO": 1,
}

_RISK_LEVELS = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE", "UNKNOWN")
_OPPORTUNITY_LEVELS = ("HIGH", "MEDIUM", "LOW", "NONE", "UNKNOWN")
_READINESS_STATES = ("READY", "DEGRADED", "BLOCKED", "STALE", "UNKNOWN", "INCOMPLETE")


def _copy_items(decisions):
    return [deepcopy(dict(x)) for x in (decisions or [])]


def build_executive_decision_summary(decisions):
    items = _copy_items(decisions)
    review_required = sum(
        1 for x in items
        if str(x.get("recommendation_state") or "").upper() in {"REVIEW", "BLOCKED"}
    )
    blocked = sum(
        1 for x in items
        if str(x.get("readiness") or "").upper() == "BLOCKED"
    )

    return {
        "total_decisions": len(items),
        "review_required": review_required,
        "blocked": blocked,
        "execution_authority": "NONE",
        "approval_authority": "NONE",
        "mutation_allowed": False,
    }


def list_decisions_requiring_review(decisions):
    items = [
        x for x in _copy_items(decisions)
        if str(x.get("recommendation_state") or "").upper() in {"REVIEW", "BLOCKED"}
    ]
    items.sort(
        key=lambda x: (
            -_PRIORITY_RANK.get(str(x.get("priority") or "INFO").upper(), 0),
            str(x.get("decision_id") or ""),
        )
    )
    return items


def _distribution(decisions, field, allowed):
    counts = {key: 0 for key in allowed}
    for item in _copy_items(decisions):
        value = str(item.get(field) or "UNKNOWN").upper()
        if value not in counts:
            value = "UNKNOWN"
        counts[value] += 1
    return counts


def build_risk_summary(decisions):
    return _distribution(decisions, "risk_level", _RISK_LEVELS)


def build_opportunity_summary(decisions):
    return _distribution(decisions, "opportunity_level", _OPPORTUNITY_LEVELS)


def build_readiness_distribution(decisions):
    return _distribution(decisions, "readiness", _READINESS_STATES)
