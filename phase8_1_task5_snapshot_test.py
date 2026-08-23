from copy import deepcopy

from executive_intelligence_snapshot import (
    SNAPSHOT_FIELDS,
    SNAPSHOT_STATUSES,
    ImmutableKPISnapshotStore,
    build_snapshot_id,
    create_snapshot,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def expect_error(name, fn, code):
    try:
        fn()
    except ValueError as exc:
        ok(name, str(exc) == code)
        return
    raise AssertionError(name)


def main():
    required_fields = {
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
    }

    ok(
        "EI_805_SNAPSHOT_CONTRACT_PASS",
        set(SNAPSHOT_FIELDS) >= required_fields
        and SNAPSHOT_STATUSES == (
            "VALID",
            "PARTIAL",
            "UNKNOWN",
            "INVALID",
        ),
    )

    base_args = {
        "metric_id": "revenue",
        "period_start": "2026-08-01T00:00:00+00:00",
        "period_end": "2026-08-21T23:59:59+00:00",
        "value": 125000,
        "unit": "PHP",
        "dimension": "EXECUTIVE",
        "observed_at": "2026-08-21T09:00:00+00:00",
        "captured_at": "2026-08-21T10:00:00+00:00",
        "source_reference": "phase7:7-1:live-001",
        "lineage_id": "lineage-001",
        "evidence_fingerprint": "a" * 64,
        "freshness": "FRESH",
        "status": "VALID",
        "lineage_status": "VALID",
    }

    snapshot_id = build_snapshot_id(
        metric_id=base_args["metric_id"],
        period_start=base_args["period_start"],
        period_end=base_args["period_end"],
        observed_at=base_args["observed_at"],
        source_reference=base_args["source_reference"],
        evidence_fingerprint=base_args["evidence_fingerprint"],
    )

    ok(
        "EI_805_SNAPSHOT_ID_PASS",
        isinstance(snapshot_id, str)
        and len(snapshot_id) == 64,
    )

    snapshot_id_2 = build_snapshot_id(
        metric_id=base_args["metric_id"],
        period_start=base_args["period_start"],
        period_end=base_args["period_end"],
        observed_at=base_args["observed_at"],
        source_reference=base_args["source_reference"],
        evidence_fingerprint=base_args["evidence_fingerprint"],
    )

    ok(
        "EI_805_DETERMINISTIC_ID_PASS",
        snapshot_id == snapshot_id_2,
    )

    snapshot = create_snapshot(**base_args)

    ok(
        "EI_805_SNAPSHOT_CREATE_PASS",
        snapshot["snapshot_id"] == snapshot_id
        and snapshot["metric_id"] == "revenue"
        and snapshot["value"] == 125000.0
        and snapshot["status"] == "VALID",
    )

    zero_args = dict(base_args)
    zero_args["metric_id"] = "zero_metric"
    zero_args["value"] = 0

    zero_snapshot = create_snapshot(**zero_args)

    ok(
        "EI_805_ZERO_VALUE_PRESERVED_PASS",
        zero_snapshot["value"] == 0.0,
    )

    missing_args = dict(base_args)
    missing_args["metric_id"] = "missing_metric"
    missing_args["value"] = None
    missing_args["status"] = "UNKNOWN"

    missing_snapshot = create_snapshot(**missing_args)

    ok(
        "EI_805_MISSING_NOT_ZERO_PASS",
        missing_snapshot["value"] is None,
    )

    ok(
        "EI_805_LINEAGE_BINDING_PASS",
        snapshot["lineage_id"] == "lineage-001",
    )

    ok(
        "EI_805_FINGERPRINT_BINDING_PASS",
        snapshot["evidence_fingerprint"] == "a" * 64,
    )

    ok(
        "EI_805_FRESHNESS_PRESERVED_PASS",
        snapshot["freshness"] == "FRESH",
    )

    store = ImmutableKPISnapshotStore()

    saved = store.append(snapshot)

    ok(
        "EI_805_HISTORICAL_IMMUTABILITY_PASS",
        saved == snapshot,
    )

    duplicate = store.append(deepcopy(snapshot))

    ok(
        "EI_805_DUPLICATE_IDEMPOTENCY_PASS",
        duplicate == snapshot
        and len(store.history()) == 1,
    )

    changed = deepcopy(snapshot)
    changed["value"] = 200000.0

    expect_error(
        "EI_805_MUTATION_CONFLICT_REJECTION_PASS",
        lambda: store.append(changed),
        "SNAPSHOT_IMMUTABLE_CONFLICT",
    )

    read_copy = store.get(snapshot["snapshot_id"])
    read_copy["value"] = 999999.0

    stored_again = store.get(snapshot["snapshot_id"])

    ok(
        "EI_805_READ_COPY_ISOLATION_PASS",
        stored_again["value"] == 125000.0,
    )

    second_args = dict(base_args)
    second_args["observed_at"] = "2026-08-22T09:00:00+00:00"
    second_args["captured_at"] = "2026-08-22T10:00:00+00:00"
    second_args["value"] = 130000
    second_args["evidence_fingerprint"] = "b" * 64

    second_snapshot = create_snapshot(**second_args)
    store.append(second_snapshot)

    history = store.history()

    ok(
        "EI_805_HISTORY_APPEND_ONLY_PASS",
        len(history) == 2
        and history[0]["snapshot_id"] != history[1]["snapshot_id"],
    )

    unknown_lineage_args = dict(base_args)
    unknown_lineage_args["metric_id"] = "unknown_lineage_metric"
    unknown_lineage_args["lineage_status"] = "UNKNOWN"
    unknown_lineage_args["status"] = "VALID"

    unknown_lineage_snapshot = create_snapshot(
        **unknown_lineage_args
    )

    ok(
        "EI_805_UNKNOWN_LINEAGE_NOT_VALID_PASS",
        unknown_lineage_snapshot["status"] == "UNKNOWN",
    )

    ok(
        "EI_805_NO_UPDATE_DELETE_PASS",
        not hasattr(store, "update")
        and not hasattr(store, "replace")
        and not hasattr(store, "delete"),
    )

    print("EI_805_SNAPSHOT_GATE_PASS = True")


if __name__ == "__main__":
    main()
