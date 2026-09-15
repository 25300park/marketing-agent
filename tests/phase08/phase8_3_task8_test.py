# -*- coding: utf-8 -*-
from executive_decision_readiness import evaluate_decision_readiness

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 8 DECISION READINESS ===")

ready = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=False,
)
require(ready["readiness"] == "READY", "EI_838_READY")

blocked = evaluate_decision_readiness(
    lineage_status="BROKEN",
    freshness_state="FRESH",
    blocker=True,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=False,
)
require(blocked["readiness"] == "BLOCKED", "EI_838_BLOCKED")

stale = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="STALE",
    blocker=False,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=False,
)
require(stale["readiness"] == "STALE", "EI_838_STALE")

unknown = evaluate_decision_readiness(
    lineage_status="UNKNOWN",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=False,
)
require(unknown["readiness"] == "UNKNOWN", "EI_838_UNKNOWN")

incomplete = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=False,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=False,
)
require(incomplete["readiness"] == "INCOMPLETE", "EI_838_INCOMPLETE")

degraded = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=True,
)
require(degraded["readiness"] == "DEGRADED", "EI_838_DEGRADED")

conflict = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CONFLICT",
    deterministic=True,
    degraded=False,
)
require(conflict["readiness"] == "BLOCKED", "EI_838_CONFLICT_BLOCKED")

missing_authority = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=True,
    authority_status="UNKNOWN",
    conflict_state="CLEAR",
    deterministic=True,
    degraded=False,
)
require(missing_authority["readiness"] == "UNKNOWN", "EI_838_AUTHORITY_UNKNOWN")

not_deterministic = evaluate_decision_readiness(
    lineage_status="VALID",
    freshness_state="FRESH",
    blocker=False,
    evidence_complete=True,
    authority_status="KNOWN",
    conflict_state="CLEAR",
    deterministic=False,
    degraded=False,
)
require(not_deterministic["readiness"] == "INCOMPLETE", "EI_838_DETERMINISM_REQUIRED")

require(
    ready["execution_authority"] == "NONE"
    and ready["approval_authority"] == "NONE",
    "EI_838_NO_AUTHORITY_GRANT",
)

# Precedence: BLOCKED must win over STALE/UNKNOWN/INCOMPLETE/DEGRADED.
precedence = evaluate_decision_readiness(
    lineage_status="UNKNOWN",
    freshness_state="STALE",
    blocker=True,
    evidence_complete=False,
    authority_status="UNKNOWN",
    conflict_state="CONFLICT",
    deterministic=False,
    degraded=True,
)
require(precedence["readiness"] == "BLOCKED", "EI_838_PRECEDENCE")

print("PHASE8_3_TASK8 = PASS")
