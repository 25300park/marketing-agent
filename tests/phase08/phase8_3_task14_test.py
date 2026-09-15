# -*- coding: utf-8 -*-
from executive_recommendation_snapshot import (
    create_recommendation_snapshot,
    get_recommendation_snapshot,
    list_recommendation_snapshots,
    clear_recommendation_snapshots_for_test,
)

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 14 RECOMMENDATION SNAPSHOT ===")

clear_recommendation_snapshots_for_test()

payload = {
    "decision_id": "DEC-1",
    "source_fingerprint": "fp-001",
    "recommendation": "REVIEW",
    "priority": "HIGH",
    "confidence": {"score": 0.91, "classification": "HIGH"},
    "readiness": "READY",
    "evidence_refs": ["EV-1", "EV-2"],
    "lineage_refs": ["LIN-1"],
    "created_at": "2026-08-27T00:00:00+09:00",
    "version": "EXECUTIVE_RECOMMENDATION_SNAPSHOT/v1",
}

first = create_recommendation_snapshot(**payload)
require(first["snapshot_id"].startswith("ERS-"), "EI_8314_DETERMINISTIC_ID_PREFIX")
require(len(first["snapshot_id"]) == 20, "EI_8314_DETERMINISTIC_ID_LENGTH")

second = create_recommendation_snapshot(**payload)
require(second["snapshot_id"] == first["snapshot_id"], "EI_8314_IDEMPOTENT_ID")
require(len(list_recommendation_snapshots()) == 1, "EI_8314_IDEMPOTENT_SINGLE_RECORD")

fetched = get_recommendation_snapshot(first["snapshot_id"])
require(fetched["decision_id"] == "DEC-1", "EI_8314_GET_BY_ID")

fetched["evidence_refs"].append("MUTATED")
fetched_again = get_recommendation_snapshot(first["snapshot_id"])
require(
    fetched_again["evidence_refs"] == ["EV-1", "EV-2"],
    "EI_8314_COPY_ISOLATION",
)

third = create_recommendation_snapshot(
    **dict(payload, decision_id="DEC-2", source_fingerprint="fp-002")
)
require(third["snapshot_id"] != first["snapshot_id"], "EI_8314_DISTINCT_SNAPSHOT")
require(len(list_recommendation_snapshots()) == 2, "EI_8314_APPEND_ONLY")

try:
    create_recommendation_snapshot(
        **dict(payload, recommendation="MONITOR")
    )
except ValueError as exc:
    require("snapshot_conflict" in str(exc), "EI_8314_CONFLICT_REJECTED")
else:
    raise AssertionError("EI_8314_CONFLICT_REJECTED")

require(
    first["execution_authority"] == "NONE"
    and first["approval_authority"] == "NONE",
    "EI_8314_NO_AUTHORITY",
)

print("PHASE8_3_TASK14 = PASS")
