# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


LINEAGE_BINDING_VERSION = "EXECUTIVE_KPI_LINEAGE_BINDING/v1"

LINEAGE_STATES = (
    "VALID",
    "UNKNOWN",
    "BROKEN",
    "MISMATCH",
)

_LINEAGE_PRECEDENCE = {
    "VALID": 0,
    "UNKNOWN": 1,
    "BROKEN": 2,
    "MISMATCH": 3,
}


def _canonicalize(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def build_source_fingerprint(evidence):
    payload = deepcopy(evidence)

    canonical = _canonicalize(payload)

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def _evaluate_binding(binding):
    source_phase = binding.get("source_phase")
    source_domain = binding.get("source_domain")
    source_record_id = binding.get("source_record_id")
    source_evidence_id = binding.get("source_evidence_id")
    expected_fingerprint = binding.get("expected_fingerprint")
    evidence = binding.get("evidence")

    if source_evidence_id is None or evidence is None:
        return "UNKNOWN", None

    if (
        not str(source_phase or "").strip()
        or not str(source_domain or "").strip()
        or not str(source_record_id or "").strip()
    ):
        return "BROKEN", None

    actual_fingerprint = build_source_fingerprint(
        evidence
    )

    if (
        expected_fingerprint is not None
        and str(expected_fingerprint).strip()
        != actual_fingerprint
    ):
        return "MISMATCH", actual_fingerprint

    return "VALID", actual_fingerprint


def bind_kpi_lineage(
    *,
    kpi_id,
    source_bindings,
):
    bindings = deepcopy(
        source_bindings or []
    )

    evaluated_bindings = []
    statuses = []
    combined_source_refs = []

    for binding in bindings:
        status, actual_fingerprint = _evaluate_binding(
            binding
        )

        statuses.append(status)

        normalized_binding = deepcopy(binding)
        normalized_binding["lineage_status"] = status
        normalized_binding["source_fingerprint"] = (
            actual_fingerprint
        )

        evaluated_bindings.append(
            normalized_binding
        )

        for ref in binding.get("source_refs", []) or []:
            normalized_ref = str(ref or "").strip()

            if normalized_ref:
                combined_source_refs.append(
                    normalized_ref
                )

    if statuses:
        lineage_status = max(
            statuses,
            key=lambda status: _LINEAGE_PRECEDENCE[
                status
            ],
        )
    else:
        lineage_status = "UNKNOWN"

    fingerprint_payload = {
        "kpi_id": str(kpi_id),
        "source_bindings": evaluated_bindings,
        "combined_source_refs": sorted(
            set(combined_source_refs)
        ),
        "lineage_status": lineage_status,
    }

    evidence_fingerprint = build_source_fingerprint(
        fingerprint_payload
    )

    return {
        "kpi_id": str(kpi_id),
        "lineage_status": lineage_status,
        "source_bindings": evaluated_bindings,
        "combined_source_refs": sorted(
            set(combined_source_refs)
        ),
        "evidence_fingerprint": evidence_fingerprint,
    }
