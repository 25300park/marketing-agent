# -*- coding: utf-8 -*-
"""Phase 8-3 executive decision lineage construction and verification."""

def _copy(values):
    return list(values or [])


def build_decision_lineage(
    *,
    decision_id,
    phase8_2_refs,
    phase8_1_refs,
    phase7_refs,
    source_record_ids,
    source_evidence_ids,
    source_fingerprint,
):
    p82 = _copy(phase8_2_refs)
    p81 = _copy(phase8_1_refs)
    p7 = _copy(phase7_refs)
    records = _copy(source_record_ids)
    evidence = _copy(source_evidence_ids)
    fingerprint = str(source_fingerprint or "").strip()

    required_ok = bool(
        decision_id
        and p82
        and p81
        and p7
        and records
        and evidence
        and fingerprint
    )

    return {
        "decision_id": str(decision_id),
        "phase8_2_refs": p82,
        "phase8_1_refs": p81,
        "phase7_refs": p7,
        "source_record_ids": records,
        "source_evidence_ids": evidence,
        "source_fingerprint": fingerprint or None,
        "status": "VALID" if required_ok else "BROKEN",
        "upstream_mutation_allowed": False,
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }


def verify_decision_lineage(
    lineage,
    *,
    expected_source_fingerprint,
):
    item = dict(lineage or {})
    expected = str(expected_source_fingerprint or "").strip()
    actual = str(item.get("source_fingerprint") or "").strip()

    required = (
        item.get("decision_id")
        and item.get("phase8_2_refs")
        and item.get("phase8_1_refs")
        and item.get("phase7_refs")
        and item.get("source_record_ids")
        and item.get("source_evidence_ids")
        and actual
    )

    status = "VALID"
    reason = "lineage verified"

    if not required:
        status = "BROKEN"
        reason = "required lineage reference missing"
    elif expected and actual != expected:
        status = "BROKEN"
        reason = "source fingerprint mismatch"

    return {
        "status": status,
        "reason": reason,
        "decision_id": item.get("decision_id"),
        "source_fingerprint": actual or None,
        "expected_source_fingerprint": expected or None,
        "upstream_mutation_allowed": False,
        "execution_authority": "NONE",
        "approval_authority": "NONE",
    }
