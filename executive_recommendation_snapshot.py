# -*- coding: utf-8 -*-
"""Phase 8-3 append-only executive recommendation snapshots."""

from copy import deepcopy
from executive_decision_determinism import decision_fingerprint

SNAPSHOT_VERSION = "EXECUTIVE_RECOMMENDATION_SNAPSHOT/v1"

_STORE = {}


def _snapshot_identity(decision_id, source_fingerprint):
    base = {
        "decision_id": str(decision_id),
        "source_fingerprint": str(source_fingerprint),
        "version": SNAPSHOT_VERSION,
    }
    digest = decision_fingerprint(base)
    return "ERS-" + digest[:16]


def _canonical_snapshot_payload(
    *,
    decision_id,
    source_fingerprint,
    recommendation,
    priority,
    confidence,
    readiness,
    evidence_refs,
    lineage_refs,
    created_at,
    version,
):
    return {
        "decision_id": str(decision_id),
        "source_fingerprint": str(source_fingerprint),
        "recommendation": str(recommendation),
        "priority": str(priority),
        "confidence": deepcopy(confidence),
        "readiness": str(readiness),
        "evidence_refs": list(evidence_refs or []),
        "lineage_refs": list(lineage_refs or []),
        "created_at": str(created_at),
        "version": str(version),
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }


def create_recommendation_snapshot(
    *,
    decision_id,
    source_fingerprint,
    recommendation,
    priority,
    confidence,
    readiness,
    evidence_refs,
    lineage_refs,
    created_at,
    version,
):
    if str(version) != SNAPSHOT_VERSION:
        raise ValueError("snapshot_version_invalid")

    snapshot_id = _snapshot_identity(decision_id, source_fingerprint)
    payload = _canonical_snapshot_payload(
        decision_id=decision_id,
        source_fingerprint=source_fingerprint,
        recommendation=recommendation,
        priority=priority,
        confidence=confidence,
        readiness=readiness,
        evidence_refs=evidence_refs,
        lineage_refs=lineage_refs,
        created_at=created_at,
        version=version,
    )

    existing = _STORE.get(snapshot_id)
    if existing is not None:
        if existing != payload:
            raise ValueError("snapshot_conflict")
        result = deepcopy(existing)
        result["snapshot_id"] = snapshot_id
        return result

    _STORE[snapshot_id] = deepcopy(payload)
    result = deepcopy(payload)
    result["snapshot_id"] = snapshot_id
    return result


def get_recommendation_snapshot(snapshot_id):
    item = _STORE.get(str(snapshot_id))
    if item is None:
        return None
    result = deepcopy(item)
    result["snapshot_id"] = str(snapshot_id)
    return result


def list_recommendation_snapshots():
    items = []
    for snapshot_id in sorted(_STORE):
        item = deepcopy(_STORE[snapshot_id])
        item["snapshot_id"] = snapshot_id
        items.append(item)
    return items


def clear_recommendation_snapshots_for_test():
    _STORE.clear()
