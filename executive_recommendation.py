# -*- coding: utf-8 -*-
"""Phase 8-3 executive recommendation projection.

Advisory/read-only only. No execution, approval, publishing, budget, or provider authority.
"""

from src.foundations.executive_decision_contracts import RECOMMENDATION_STATES


def build_executive_recommendation(decision_context):
    c = dict(decision_context or {})
    readiness = str(c.get("readiness") or "UNKNOWN").upper()
    evidence_complete = bool(c.get("evidence_complete"))
    risk_level = str(c.get("risk_level") or "UNKNOWN").upper()
    opportunity_level = str(c.get("opportunity_level") or "UNKNOWN").upper()
    decision_type = str(c.get("decision_type") or "DATA_QUALITY_REVIEW").upper()

    if readiness == "BLOCKED":
        state = "BLOCKED"
        action = "Review blockers and supporting evidence before any human decision."
    elif not evidence_complete or readiness in {"UNKNOWN", "INCOMPLETE"}:
        state = "INSUFFICIENT_EVIDENCE"
        action = "Review missing or incomplete evidence before deciding."
    elif readiness == "STALE":
        state = "DEFER"
        action = "Refresh stale evidence and reassess before deciding."
    elif readiness == "DEGRADED":
        state = "MONITOR"
        action = "Monitor the condition and review degraded evidence quality."
    else:
        state = "REVIEW"
        action = "Review the decision evidence and determine the appropriate human action."

    if state not in RECOMMENDATION_STATES:
        raise AssertionError("recommendation_state_contract_violation")

    return {
        "recommendation_state": state,
        "decision_type": decision_type,
        "risk_level": risk_level,
        "opportunity_level": opportunity_level,
        "readiness": readiness,
        "recommended_human_action": action,
        "action_authority": "NONE",
        "approval_authority": "NONE",
        "execution_authority": "NONE",
        "external_delivery": "FORBIDDEN",
    }
