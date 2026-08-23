# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


SNAPSHOT_VERSION = "EXECUTIVE_KPI_SNAPSHOT/v1"

SNAPSHOT_FIELDS = (
    "snapshot_id",
    "version",
    "metric_id",
    "period_start",
    "period_end",
    "value",
    "unit",
    "dimension",
    "observed_at",
    "captured_at",
    "source_reference",
    "lineage_id",
    "evidence_fingerprint",
    "freshness",
    "status",
)

SNAPSHOT_STATUSES = (
    "VALID",
    "PARTIAL",
    "UNKNOWN",
    "INVALID",
)

FRESHNESS_STATES = (
    "FRESH",
    "STALE",
    "EXPIRED",
    "UNKNOWN",
)

LINEAGE_STATUSES = (
    "VALID",
    "MISSING",
    "BROKEN",
    "MISMATCH",
    "UNKNOWN",
)


def _canonical_json(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _normalize_text(value):
    return str(value or "").strip()


def build_snapshot_id(
    *,
    metric_id,
    period_start,
    period_end,
    observed_at,
    source_reference,
    evidence_fingerprint,
):
    payload = {
        "metric_id": _normalize_text(metric_id),
        "period_start": _normalize_text(period_start),
        "period_end": _normalize_text(period_end),
        "observed_at": _normalize_text(observed_at),
        "source_reference": _normalize_text(source_reference),
        "evidence_fingerprint": _normalize_text(
            evidence_fingerprint
        ),
    }

    return hashlib.sha256(
        _canonical_json(payload).encode("utf-8")
    ).hexdigest()


def _normalize_value(value):
    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError("SNAPSHOT_VALUE_INVALID")


def create_snapshot(
    *,
    metric_id,
    period_start,
    period_end,
    value,
    unit,
    dimension,
    observed_at,
    captured_at,
    source_reference,
    lineage_id,
    evidence_fingerprint,
    freshness,
    status,
    lineage_status,
):
    metric_id = _normalize_text(metric_id)

    if not metric_id:
        raise ValueError("SNAPSHOT_METRIC_ID_REQUIRED")

    freshness = _normalize_text(freshness).upper()

    if freshness not in FRESHNESS_STATES:
        raise ValueError("SNAPSHOT_FRESHNESS_INVALID")

    status = _normalize_text(status).upper()

    if status not in SNAPSHOT_STATUSES:
        raise ValueError("SNAPSHOT_STATUS_INVALID")

    lineage_status = _normalize_text(
        lineage_status
    ).upper()

    if lineage_status not in LINEAGE_STATUSES:
        raise ValueError("SNAPSHOT_LINEAGE_STATUS_INVALID")

    normalized_value = _normalize_value(value)

    # Missing/unknown lineage must never become VALID.
    if lineage_status != "VALID" and status == "VALID":
        status = "UNKNOWN"

    # Missing KPI value must never be represented as zero.
    if normalized_value is None and status == "VALID":
        status = "UNKNOWN"

    snapshot_id = build_snapshot_id(
        metric_id=metric_id,
        period_start=period_start,
        period_end=period_end,
        observed_at=observed_at,
        source_reference=source_reference,
        evidence_fingerprint=evidence_fingerprint,
    )

    return {
        "snapshot_id": snapshot_id,
        "version": SNAPSHOT_VERSION,
        "metric_id": metric_id,
        "period_start": _normalize_text(period_start),
        "period_end": _normalize_text(period_end),
        "value": normalized_value,
        "unit": _normalize_text(unit),
        "dimension": _normalize_text(dimension),
        "observed_at": _normalize_text(observed_at),
        "captured_at": _normalize_text(captured_at),
        "source_reference": _normalize_text(
            source_reference
        ),
        "lineage_id": _normalize_text(lineage_id),
        "evidence_fingerprint": _normalize_text(
            evidence_fingerprint
        ),
        "freshness": freshness,
        "status": status,
    }


class ImmutableKPISnapshotStore:
    def __init__(self):
        self._snapshots = {}
        self._order = []

    def append(self, snapshot):
        record = deepcopy(snapshot)

        snapshot_id = _normalize_text(
            record.get("snapshot_id")
        )

        if not snapshot_id:
            raise ValueError("SNAPSHOT_ID_REQUIRED")

        existing = self._snapshots.get(snapshot_id)

        if existing is not None:
            if existing != record:
                raise ValueError(
                    "SNAPSHOT_IMMUTABLE_CONFLICT"
                )

            return deepcopy(existing)

        self._snapshots[snapshot_id] = deepcopy(record)
        self._order.append(snapshot_id)

        return deepcopy(record)

    def get(self, snapshot_id):
        record = self._snapshots.get(
            _normalize_text(snapshot_id)
        )

        return deepcopy(record) if record is not None else None

    def history(self):
        return [
            deepcopy(self._snapshots[snapshot_id])
            for snapshot_id in self._order
        ]
