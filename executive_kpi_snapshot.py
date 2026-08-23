# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


SNAPSHOT_VERSION = "EXECUTIVE_KPI_IMMUTABLE_SNAPSHOT/v1"


def _canonical_payload(payload):
    data = deepcopy(payload)

    identity_fields = {
        "kpi_id": data.get("kpi_id"),
        "value": data.get("value"),
        "unit": data.get("unit"),
        "dimension": data.get("dimension"),
        "dimension_key": data.get("dimension_key"),
        "period_start": data.get("period_start"),
        "period_end": data.get("period_end"),
        "availability": data.get("availability"),
        "source_refs": sorted(
            {
                str(ref).strip()
                for ref in data.get("source_refs", []) or []
                if str(ref or "").strip()
            }
        ),
        "lineage_status": data.get("lineage_status"),
        "evidence_fingerprint": data.get(
            "evidence_fingerprint"
        ),
    }

    return identity_fields


def build_snapshot_id(payload):
    canonical = json.dumps(
        _canonical_payload(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def create_kpi_snapshot(payload):
    data = deepcopy(payload)

    lineage_status = str(
        data.get("lineage_status") or ""
    ).strip().upper()

    if lineage_status != "VALID":
        raise ValueError(
            "SNAPSHOT_LINEAGE_NOT_VALID"
        )

    source_refs = sorted(
        {
            str(ref).strip()
            for ref in data.get("source_refs", []) or []
            if str(ref or "").strip()
        }
    )

    normalized = {
        "snapshot_id": build_snapshot_id(data),
        "kpi_id": str(
            data.get("kpi_id") or ""
        ).strip(),
        "value": data.get("value"),
        "unit": str(
            data.get("unit") or ""
        ).strip(),
        "dimension": str(
            data.get("dimension") or ""
        ).strip().upper(),
        "dimension_key": str(
            data.get("dimension_key") or ""
        ).strip(),
        "period_start": str(
            data.get("period_start") or ""
        ).strip(),
        "period_end": str(
            data.get("period_end") or ""
        ).strip(),
        "availability": str(
            data.get("availability") or ""
        ).strip().upper(),
        "source_refs": source_refs,
        "lineage_status": lineage_status,
        "evidence_fingerprint": str(
            data.get("evidence_fingerprint") or ""
        ).strip(),
        "created_at": str(
            data.get("created_at") or ""
        ).strip(),
    }

    return normalized


class ExecutiveKPISnapshotStore:
    def __init__(self):
        self._snapshots = {}

    def save(self, snapshot):
        data = deepcopy(snapshot)

        snapshot_id = str(
            data.get("snapshot_id") or ""
        ).strip()

        if not snapshot_id:
            raise ValueError("SNAPSHOT_ID_REQUIRED")

        existing = self._snapshots.get(
            snapshot_id
        )

        if existing is not None:
            if existing != data:
                raise ValueError(
                    "SNAPSHOT_MUTATION_CONFLICT"
                )

            return deepcopy(existing)

        self._snapshots[snapshot_id] = deepcopy(
            data
        )

        return deepcopy(
            self._snapshots[snapshot_id]
        )

    def get(self, snapshot_id):
        snapshot = self._snapshots.get(
            str(snapshot_id)
        )

        return (
            deepcopy(snapshot)
            if snapshot is not None
            else None
        )

    def list(self):
        return [
            deepcopy(snapshot)
            for snapshot in self._snapshots.values()
        ]
