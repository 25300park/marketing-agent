# -*- coding: utf-8 -*-
"""Phase 8-3 executive recommendation priority classification."""

from src.foundations.executive_decision_contracts import PRIORITY_LEVELS

_RISK_TO_PRIORITY = {
    "CRITICAL": "CRITICAL",
    "HIGH": "HIGH",
    "MEDIUM": "MEDIUM",
    "LOW": "LOW",
    "NONE": "INFO",
    "UNKNOWN": "INFO",
}


def classify_recommendation_priority(
    *,
    risk_level,
    readiness,
    human_action_required,
    evidence_fresh,
    include_meta=False,
):
    risk = str(risk_level or "UNKNOWN").strip().upper()
    readiness = str(readiness or "UNKNOWN").strip().upper()

    priority = _RISK_TO_PRIORITY.get(risk, "INFO")

    # Readiness may affect whether a recommendation is actionable, but it must
    # never create authority or silently inflate risk priority.
    if priority == "INFO" and bool(human_action_required):
        if readiness in {"DEGRADED", "STALE", "UNKNOWN", "INCOMPLETE"}:
            priority = "LOW"

    if priority not in PRIORITY_LEVELS:
        raise AssertionError("priority_contract_violation")

    if not include_meta:
        return priority

    return {
        "priority": priority,
        "risk_level": risk,
        "readiness": readiness,
        "human_action_required": bool(human_action_required),
        "evidence_fresh": bool(evidence_fresh),
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }
