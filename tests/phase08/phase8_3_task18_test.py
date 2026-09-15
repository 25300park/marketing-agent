# -*- coding: utf-8 -*-
from copy import deepcopy

from verification.history.executive_decision_e2e import build_executive_decision_chain
from executive_recommendation_snapshot import (
    clear_recommendation_snapshots_for_test,
    list_recommendation_snapshots,
)

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 18 FULL E2E / REGRESSION ===")

clear_recommendation_snapshots_for_test()

upstream = {
    "decision_id": "DEC-E2E-1",
    "scope_type": "CAMPAIGN",
    "scope_id": "CMP-1",
    "signal_id": "SIG-E2E-1",
    "signal_type": "PERFORMANCE",
    "value": 80,
    "baseline_value": 100,
    "trend_points": [100, 90, 80],
    "source_refs": ["KPI-1", "KPI-2", "KPI-3"],
    "phase8_2_refs": ["KPI-SNAPSHOT-1"],
    "phase8_1_refs": ["HEALTH-1", "READINESS-1"],
    "phase7_refs": ["EVIDENCE-7-1"],
    "source_record_ids": ["REC-1"],
    "source_evidence_ids": ["EV-1", "EV-2", "EV-3"],
    "source_fingerprint": "fp-e2e-001",
    "freshness_state": "FRESH",
    "authority_status": "KNOWN",
    "conflict_state": "CLEAR",
    "evidence_complete": True,
    "evidence_quality": 0.90,
    "provider_health": "HEALTHY",
    "cost_state": "HEALTHY",
    "funnel_state": "HEALTHY",
    "data_quality_state": "HEALTHY",
    "observed_at": "2026-08-27T01:00:00+09:00",
    "created_at": "2026-08-27T01:00:00+09:00",
}

original = deepcopy(upstream)
result = build_executive_decision_chain(upstream)

require(result["signal"]["state"] == "NEGATIVE", "EI_8318_SIGNAL")
require(result["trend"]["state"] == "DECLINING", "EI_8318_TREND")
require(
    any(x["risk_type"] == "PERFORMANCE_DECLINE" for x in result["risks"]),
    "EI_8318_RISK",
)
require(result["readiness"]["readiness"] == "READY", "EI_8318_READINESS")
require(
    result["recommendation"]["recommendation_state"] == "REVIEW",
    "EI_8318_RECOMMENDATION",
)
require(result["priority"] == "HIGH", "EI_8318_PRIORITY")
require(
    result["confidence"]["classification"] == "HIGH",
    "EI_8318_CONFIDENCE",
)
require(result["snapshot"]["snapshot_id"].startswith("ERS-"), "EI_8318_SNAPSHOT")
require(
    result["read_model"]["summary"]["total_decisions"] == 1,
    "EI_8318_READ_MODEL",
)
require(upstream == original, "EI_8318_UPSTREAM_IMMUTABLE")
require(
    result["execution_authority"] == "NONE"
    and result["approval_authority"] == "NONE",
    "EI_8318_ZERO_NEW_AUTHORITY",
)

# Idempotent replay: same normalized evidence produces same snapshot.
repeat = build_executive_decision_chain(deepcopy(upstream))
require(
    repeat["snapshot"]["snapshot_id"] == result["snapshot"]["snapshot_id"],
    "EI_8318_IDEMPOTENT_REPLAY",
)
require(len(list_recommendation_snapshots()) == 1, "EI_8318_APPEND_ONLY_IDEMPOTENT")

# Broken lineage fails closed.
broken = deepcopy(upstream)
broken["decision_id"] = "DEC-E2E-BROKEN"
broken["source_fingerprint"] = ""
broken_result = build_executive_decision_chain(broken)
require(
    broken_result["readiness"]["readiness"] == "BLOCKED",
    "EI_8318_BROKEN_LINEAGE_BLOCKED",
)
require(
    broken_result["recommendation"]["recommendation_state"] == "BLOCKED",
    "EI_8318_BROKEN_LINEAGE_RECOMMENDATION",
)

# Stale evidence defers.
stale = deepcopy(upstream)
stale["decision_id"] = "DEC-E2E-STALE"
stale["source_fingerprint"] = "fp-e2e-stale"
stale["freshness_state"] = "STALE"
stale_result = build_executive_decision_chain(stale)
require(
    stale_result["readiness"]["readiness"] == "STALE",
    "EI_8318_STALE_READINESS",
)
require(
    stale_result["recommendation"]["recommendation_state"] == "DEFER",
    "EI_8318_STALE_DEFER",
)

# Conflicting evidence blocks.
conflict = deepcopy(upstream)
conflict["decision_id"] = "DEC-E2E-CONFLICT"
conflict["source_fingerprint"] = "fp-e2e-conflict"
conflict["conflict_state"] = "CONFLICT"
conflict_result = build_executive_decision_chain(conflict)
require(
    conflict_result["readiness"]["readiness"] == "BLOCKED",
    "EI_8318_CONFLICT_BLOCKED",
)

# Unsafe payload fails closed before promotion.
unsafe = deepcopy(upstream)
unsafe["decision_id"] = "DEC-E2E-UNSAFE"
unsafe["source_fingerprint"] = "fp-e2e-unsafe"
unsafe["api_key"] = "must-not-pass"
unsafe_result = build_executive_decision_chain(unsafe)
require(unsafe_result["safety"]["safe"] is False, "EI_8318_UNSAFE_DETECTED")
require(
    unsafe_result["readiness"]["readiness"] == "BLOCKED",
    "EI_8318_UNSAFE_BLOCKED",
)

print("PHASE8_3_TASK18 = PASS")
