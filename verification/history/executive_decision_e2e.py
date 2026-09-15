# -*- coding: utf-8 -*-
"""Phase 8-3 end-to-end executive decision chain.

This module only composes read-only/advisory Phase 8-3 components.
"""

from copy import deepcopy

from executive_decision_signals import build_decision_signal
from executive_decision_trends import evaluate_decision_trend
from executive_decision_risks import detect_decision_risks
from executive_decision_opportunities import detect_decision_opportunities
from executive_decision_readiness import evaluate_decision_readiness
from executive_decision_lineage import (
    build_decision_lineage,
    verify_decision_lineage,
)
from executive_decision_safety import validate_executive_decision_payload
from executive_recommendation import build_executive_recommendation
from executive_recommendation_priority import classify_recommendation_priority
from executive_recommendation_confidence import calculate_recommendation_confidence
from executive_recommendation_snapshot import create_recommendation_snapshot
from src.foundations.executive_decision_read_model import build_executive_decision_summary


def _highest_risk(risks):
    rank = {"CRITICAL": 5, "HIGH": 4, "MEDIUM": 3, "LOW": 2, "NONE": 1, "UNKNOWN": 0}
    if not risks:
        return "NONE"
    return max(
        (str(x.get("risk_level") or "UNKNOWN").upper() for x in risks),
        key=lambda x: rank.get(x, 0),
    )


def _highest_opportunity(items):
    rank = {"HIGH": 4, "MEDIUM": 3, "LOW": 2, "NONE": 1, "UNKNOWN": 0}
    if not items:
        return "NONE"
    return max(
        (str(x.get("opportunity_level") or "UNKNOWN").upper() for x in items),
        key=lambda x: rank.get(x, 0),
    )


def build_executive_decision_chain(upstream):
    src = deepcopy(dict(upstream or {}))

    safety = validate_executive_decision_payload(src)

    signal = build_decision_signal(
        signal_id=src.get("signal_id"),
        signal_type=src.get("signal_type"),
        scope_type=src.get("scope_type"),
        scope_id=src.get("scope_id"),
        value=src.get("value"),
        baseline_value=src.get("baseline_value"),
        source_refs=src.get("source_refs") or [],
        freshness=src.get("freshness_state"),
        confidence=src.get("evidence_quality"),
        observed_at=src.get("observed_at"),
    )

    lineage = build_decision_lineage(
        decision_id=src.get("decision_id"),
        phase8_2_refs=src.get("phase8_2_refs") or [],
        phase8_1_refs=src.get("phase8_1_refs") or [],
        phase7_refs=src.get("phase7_refs") or [],
        source_record_ids=src.get("source_record_ids") or [],
        source_evidence_ids=src.get("source_evidence_ids") or [],
        source_fingerprint=src.get("source_fingerprint"),
    )
    lineage_check = verify_decision_lineage(
        lineage,
        expected_source_fingerprint=src.get("source_fingerprint"),
    )

    trend = evaluate_decision_trend(
        src.get("trend_points") or [],
        lineage_status=lineage_check.get("status"),
        freshness_state=src.get("freshness_state"),
    )

    risks = detect_decision_risks({
        "performance_trend": trend.get("state"),
        "funnel_state": src.get("funnel_state"),
        "cost_state": src.get("cost_state"),
        "freshness_state": src.get("freshness_state"),
        "lineage_status": lineage_check.get("status"),
        "authority_status": src.get("authority_status"),
        "provider_health": src.get("provider_health"),
        "concentration_state": src.get("concentration_state"),
        "evidence_conflict": str(src.get("conflict_state") or "").upper() in {"CONFLICT", "CONFLICTED"},
        "data_quality_state": src.get("data_quality_state"),
    })

    opportunities = detect_decision_opportunities({
        "performance_state": "WATCH" if signal.get("state") == "NEGATIVE" else "HEALTHY",
        "funnel_state": src.get("funnel_state"),
        "cost_state": src.get("cost_state"),
        "channel_state": src.get("channel_state"),
        "content_state": src.get("content_state"),
        "provider_alternative_available": src.get("provider_alternative_available"),
        "data_quality_state": src.get("data_quality_state"),
    })

    highest_risk = _highest_risk(risks)
    highest_opportunity = _highest_opportunity(opportunities)

    blocker = (
        highest_risk == "CRITICAL"
        or lineage_check.get("status") != "VALID"
        or safety.get("safe") is False
    )

    readiness = evaluate_decision_readiness(
        lineage_status=lineage_check.get("status"),
        freshness_state=src.get("freshness_state"),
        blocker=blocker,
        evidence_complete=bool(src.get("evidence_complete")) and safety.get("safe") is True,
        authority_status=src.get("authority_status"),
        conflict_state=src.get("conflict_state"),
        deterministic=True,
        degraded=False,
    )

    recommendation = build_executive_recommendation({
        "readiness": readiness.get("readiness"),
        "evidence_complete": bool(src.get("evidence_complete")) and safety.get("safe") is True,
        "risk_level": highest_risk,
        "opportunity_level": highest_opportunity,
        "decision_type": "PERFORMANCE_REVIEW",
    })

    priority = classify_recommendation_priority(
        risk_level=highest_risk,
        readiness=readiness.get("readiness"),
        human_action_required=recommendation.get("recommendation_state") in {"REVIEW", "BLOCKED"},
        evidence_fresh=str(src.get("freshness_state") or "").upper() == "FRESH",
    )

    confidence = calculate_recommendation_confidence(
        evidence_count=len(src.get("source_evidence_ids") or []),
        evidence_quality=src.get("evidence_quality"),
        lineage_status=lineage_check.get("status"),
        freshness_state=src.get("freshness_state"),
        conflict_state=src.get("conflict_state"),
    )

    snapshot = create_recommendation_snapshot(
        decision_id=src.get("decision_id"),
        source_fingerprint=src.get("source_fingerprint"),
        recommendation=recommendation.get("recommendation_state"),
        priority=priority,
        confidence=confidence,
        readiness=readiness.get("readiness"),
        evidence_refs=src.get("source_evidence_ids") or [],
        lineage_refs=(
            (src.get("phase8_2_refs") or [])
            + (src.get("phase8_1_refs") or [])
            + (src.get("phase7_refs") or [])
        ),
        created_at=src.get("created_at"),
        version="EXECUTIVE_RECOMMENDATION_SNAPSHOT/v1",
    )

    decision_row = {
        "decision_id": src.get("decision_id"),
        "recommendation_state": recommendation.get("recommendation_state"),
        "priority": priority,
        "readiness": readiness.get("readiness"),
        "risk_level": highest_risk,
        "opportunity_level": highest_opportunity,
    }

    return {
        "signal": signal,
        "trend": trend,
        "lineage": lineage,
        "lineage_check": lineage_check,
        "safety": safety,
        "risks": deepcopy(risks),
        "opportunities": deepcopy(opportunities),
        "readiness": readiness,
        "recommendation": recommendation,
        "priority": priority,
        "confidence": confidence,
        "snapshot": snapshot,
        "read_model": {
            "summary": build_executive_decision_summary([decision_row]),
        },
        "execution_authority": "NONE",
        "approval_authority": "NONE",
        "external_delivery": "FORBIDDEN",
    }
