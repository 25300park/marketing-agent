# -*- coding: utf-8 -*-
"""Phase 8-3 deterministic executive decision readiness evaluation."""

from src.foundations.executive_decision_contracts import READINESS_STATES


def evaluate_decision_readiness(
    *,
    lineage_status,
    freshness_state,
    blocker,
    evidence_complete,
    authority_status,
    conflict_state,
    deterministic,
    degraded,
):
    lineage = str(lineage_status or "UNKNOWN").strip().upper()
    freshness = str(freshness_state or "UNKNOWN").strip().upper()
    authority = str(authority_status or "UNKNOWN").strip().upper()
    conflict = str(conflict_state or "UNKNOWN").strip().upper()

    # Approved precedence:
    # BLOCKED > STALE > UNKNOWN > INCOMPLETE > DEGRADED > READY
    if bool(blocker) or conflict in {"CONFLICT", "CONFLICTED", "BLOCKED"} or lineage == "BROKEN":
        readiness = "BLOCKED"
        reason = "critical blocker, conflict, or broken lineage"
    elif freshness in {"STALE", "EXPIRED"}:
        readiness = "STALE"
        reason = "evidence freshness is not sufficient"
    elif lineage in {"UNKNOWN", ""} or authority in {"UNKNOWN", ""}:
        readiness = "UNKNOWN"
        reason = "lineage or authority context is unknown"
    elif not bool(evidence_complete) or not bool(deterministic):
        readiness = "INCOMPLETE"
        reason = "required evidence or deterministic evaluation is incomplete"
    elif bool(degraded):
        readiness = "DEGRADED"
        reason = "decision evidence is usable with degraded quality"
    else:
        readiness = "READY"
        reason = "all decision-readiness gates passed"

    if readiness not in READINESS_STATES:
        raise AssertionError("readiness_contract_violation")

    return {
        "readiness": readiness,
        "reason": reason,
        "lineage_status": lineage,
        "freshness_state": freshness,
        "authority_status": authority,
        "conflict_state": conflict,
        "evidence_complete": bool(evidence_complete),
        "deterministic": bool(deterministic),
        "degraded": bool(degraded),
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }
