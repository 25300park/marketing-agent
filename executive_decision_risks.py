# -*- coding: utf-8 -*-
"""Phase 8-3 deterministic advisory risk detection."""

from src.foundations.executive_decision_contracts import RISK_LEVELS

_RANK = {
    "CRITICAL": 5,
    "HIGH": 4,
    "MEDIUM": 3,
    "LOW": 2,
    "NONE": 1,
    "UNKNOWN": 0,
}


def _risk(risk_type, risk_level, reason):
    level = str(risk_level).upper()
    if level not in RISK_LEVELS:
        raise ValueError("risk_level_invalid")
    return {
        "risk_type": risk_type,
        "risk_level": level,
        "reason": reason,
        "recommended_human_action": "REVIEW",
        "action_authority": "NONE",
    }


def detect_decision_risks(context):
    c = dict(context or {})
    risks = []

    performance = str(c.get("performance_trend") or "UNKNOWN").upper()
    if performance == "DECLINING":
        risks.append(_risk(
            "PERFORMANCE_DECLINE",
            "HIGH",
            "Executive performance evidence is declining.",
        ))

    funnel = str(c.get("funnel_state") or "UNKNOWN").upper()
    if funnel in {"BOTTLENECK", "CRITICAL"}:
        risks.append(_risk(
            "FUNNEL_DEGRADATION",
            "HIGH",
            "Funnel evidence indicates material degradation.",
        ))

    cost = str(c.get("cost_state") or "UNKNOWN").upper()
    if cost in {"INEFFICIENT", "CRITICAL", "WARNING"}:
        risks.append(_risk(
            "COST_INEFFICIENCY",
            "HIGH" if cost in {"INEFFICIENT", "CRITICAL"} else "MEDIUM",
            "Cost evidence indicates reduced efficiency.",
        ))

    freshness = str(c.get("freshness_state") or "UNKNOWN").upper()
    if freshness == "STALE":
        risks.append(_risk(
            "STALE_EVIDENCE",
            "MEDIUM",
            "Decision evidence is stale and requires refresh.",
        ))

    lineage = str(c.get("lineage_status") or "UNKNOWN").upper()
    if lineage == "BROKEN":
        risks.append(_risk(
            "LINEAGE_BREAK",
            "CRITICAL",
            "Required source lineage is broken.",
        ))
    elif lineage == "UNKNOWN":
        risks.append(_risk(
            "LINEAGE_BREAK",
            "UNKNOWN",
            "Source lineage status is unknown.",
        ))

    authority = str(c.get("authority_status") or "UNKNOWN").upper()
    if authority == "MISSING":
        risks.append(_risk(
            "AUTHORITY_MISSING",
            "CRITICAL",
            "Required human authority context is missing.",
        ))

    provider = str(c.get("provider_health") or "UNKNOWN").upper()
    if provider in {"UNHEALTHY", "FAILED", "BLOCKED"}:
        risks.append(_risk(
            "PROVIDER_HEALTH",
            "HIGH",
            "Provider health evidence requires human review.",
        ))

    concentration = str(c.get("concentration_state") or "UNKNOWN").upper()
    if concentration in {"HIGH", "CRITICAL"}:
        risks.append(_risk(
            "CONCENTRATION",
            "MEDIUM" if concentration == "HIGH" else "HIGH",
            "Evidence indicates material concentration risk.",
        ))

    if bool(c.get("evidence_conflict")):
        risks.append(_risk(
            "CONFLICTING_EVIDENCE",
            "HIGH",
            "Decision evidence contains unresolved conflict.",
        ))

    data_quality = str(c.get("data_quality_state") or "UNKNOWN").upper()
    if data_quality in {"POOR", "FAILED", "INVALID"}:
        risks.append(_risk(
            "DATA_QUALITY",
            "HIGH",
            "Data quality is insufficient for reliable decision support.",
        ))

    risks.sort(
        key=lambda item: (
            -_RANK[item["risk_level"]],
            item["risk_type"],
        )
    )
    return [dict(item) for item in risks]
