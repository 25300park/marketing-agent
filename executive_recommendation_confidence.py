# -*- coding: utf-8 -*-
"""Phase 8-3 deterministic recommendation confidence calculation."""

from src.foundations.executive_decision_contracts import CONFIDENCE_LEVELS


def _classify(score):
    if score is None:
        return "UNKNOWN"
    if score >= 0.80:
        return "HIGH"
    if score >= 0.55:
        return "MEDIUM"
    return "LOW"


def calculate_recommendation_confidence(
    *,
    evidence_count,
    evidence_quality,
    lineage_status,
    freshness_state,
    conflict_state,
):
    count = int(evidence_count or 0)
    lineage = str(lineage_status or "UNKNOWN").strip().upper()
    freshness = str(freshness_state or "UNKNOWN").strip().upper()
    conflict = str(conflict_state or "UNKNOWN").strip().upper()

    if (
        count <= 0
        or evidence_quality is None
        or lineage != "VALID"
    ):
        score = None
        classification = "UNKNOWN"
        reason = "required evidence or valid lineage is missing"
    else:
        quality = float(evidence_quality)
        if quality < 0.0 or quality > 1.0:
            raise ValueError("evidence_quality_out_of_range")

        count_factor = min(count / 5.0, 1.0)
        score = (quality * 0.75) + (count_factor * 0.25)

        if freshness in {"STALE", "EXPIRED"}:
            score *= 0.65

        if conflict in {"CONFLICT", "CONFLICTED"}:
            score = min(score, 0.49)

        score = round(max(0.0, min(score, 1.0)), 4)
        classification = _classify(score)
        reason = "confidence derived from evidence quantity, quality, freshness, lineage, and conflict"

    if classification not in CONFIDENCE_LEVELS:
        raise AssertionError("confidence_contract_violation")

    return {
        "score": score,
        "classification": classification,
        "reason": reason,
        "evidence_count": count,
        "lineage_status": lineage,
        "freshness_state": freshness,
        "conflict_state": conflict,
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }
