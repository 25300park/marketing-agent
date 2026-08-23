from copy import deepcopy

from executive_kpi_snapshot import (
    SNAPSHOT_VERSION,
    ExecutiveKPISnapshotStore,
    build_snapshot_id,
    create_kpi_snapshot,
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


def base_payload():
    return {
        "kpi_id": "revenue",
        "value": 125000,
        "unit": "PHP",
        "dimension": "GLOBAL",
        "dimension_key": "GLOBAL",
        "period_start": "2026-08-01T00:00:00+00:00",
        "period_end": "2026-08-31T23:59:59.999999+00:00",
        "availability": "AVAILABLE",
        "source_refs": [
            "7-1:revenue-001",
        ],
        "lineage_status": "VALID",
        "evidence_fingerprint": "a" * 64,
        "created_at": "2026-08-23T05:00:00+00:00",
    }


def main():
    ok(
        "EI_8211_SNAPSHOT_CONTRACT_PASS",
        SNAPSHOT_VERSION
        == "EXECUTIVE_KPI_IMMUTABLE_SNAPSHOT/v1",
    )

    payload = base_payload()

    snapshot = create_kpi_snapshot(payload)

    ok(
        "EI_8211_SNAPSHOT_CREATE_PASS",
        snapshot["kpi_id"] == "revenue"
        and snapshot["value"] == 125000
        and len(snapshot["snapshot_id"]) == 64,
    )

    # ---------------------------------------------------------
    # Deterministic ID
    # ---------------------------------------------------------

    first_id = build_snapshot_id(payload)
    second_id = build_snapshot_id(deepcopy(payload))

    ok(
        "EI_8211_DETERMINISTIC_ID_PASS",
        first_id == second_id
        and first_id == snapshot["snapshot_id"],
    )

    # created_at must not alter identity
    created_later = deepcopy(payload)
    created_later["created_at"] = "2026-08-24T05:00:00+00:00"

    ok(
        "EI_8211_CREATED_AT_NOT_IDENTITY_PASS",
        build_snapshot_id(created_later) == first_id,
    )

    # ---------------------------------------------------------
    # Zero value preserved
    # ---------------------------------------------------------

    zero_payload = base_payload()
    zero_payload["value"] = 0

    zero_snapshot = create_kpi_snapshot(zero_payload)

    ok(
        "EI_8211_ZERO_VALUE_PRESERVED_PASS",
        zero_snapshot["value"] == 0
        and zero_snapshot["availability"] == "AVAILABLE",
    )

    # ---------------------------------------------------------
    # None != zero
    # ---------------------------------------------------------

    none_payload = base_payload()
    none_payload["value"] = None
    none_payload["availability"] = "UNKNOWN"

    none_snapshot = create_kpi_snapshot(none_payload)

    ok(
        "EI_8211_NONE_NOT_ZERO_PASS",
        none_snapshot["value"] is None
        and none_snapshot["value"] != 0,
    )

    # ---------------------------------------------------------
    # VALID lineage required
    # ---------------------------------------------------------

    ok(
        "EI_8211_VALID_LINEAGE_REQUIRED_PASS",
        snapshot["lineage_status"] == "VALID",
    )

    for state, marker in (
        ("UNKNOWN", "EI_8211_UNKNOWN_LINEAGE_REJECTION_PASS"),
        ("BROKEN", "EI_8211_BROKEN_LINEAGE_REJECTION_PASS"),
        ("MISMATCH", "EI_8211_MISMATCH_LINEAGE_REJECTION_PASS"),
    ):
        invalid = base_payload()
        invalid["lineage_status"] = state

        expect_error(
            marker,
            lambda invalid=invalid: create_kpi_snapshot(invalid),
            "SNAPSHOT_LINEAGE_NOT_VALID",
        )

    # ---------------------------------------------------------
    # Fingerprint binding
    # ---------------------------------------------------------

    ok(
        "EI_8211_EVIDENCE_FINGERPRINT_BINDING_PASS",
        snapshot["evidence_fingerprint"] == "a" * 64,
    )

    # ---------------------------------------------------------
    # Source refs / dimension / period preserved
    # ---------------------------------------------------------

    ok(
        "EI_8211_SOURCE_REFS_PRESERVED_PASS",
        snapshot["source_refs"] == [
            "7-1:revenue-001",
        ],
    )

    ok(
        "EI_8211_DIMENSION_PRESERVED_PASS",
        snapshot["dimension"] == "GLOBAL"
        and snapshot["dimension_key"] == "GLOBAL",
    )

    ok(
        "EI_8211_PERIOD_PRESERVED_PASS",
        snapshot["period_start"]
        == "2026-08-01T00:00:00+00:00"
        and snapshot["period_end"]
        == "2026-08-31T23:59:59.999999+00:00",
    )

    # ---------------------------------------------------------
    # Store idempotency
    # ---------------------------------------------------------

    store = ExecutiveKPISnapshotStore()

    saved_first = store.save(snapshot)
    saved_second = store.save(
        create_kpi_snapshot(deepcopy(payload))
    )

    ok(
        "EI_8211_DUPLICATE_IDEMPOTENCY_PASS",
        saved_first == saved_second
        and len(store.list()) == 1,
    )

    # ---------------------------------------------------------
    # Mutation conflict
    # ---------------------------------------------------------

    conflict = deepcopy(snapshot)
    conflict["value"] = 999999

    expect_error(
        "EI_8211_MUTATION_CONFLICT_REJECTION_PASS",
        lambda: store.save(conflict),
        "SNAPSHOT_MUTATION_CONFLICT",
    )

    # ---------------------------------------------------------
    # Historical immutability
    # ---------------------------------------------------------

    original_saved = store.get(snapshot["snapshot_id"])

    ok(
        "EI_8211_HISTORICAL_IMMUTABILITY_PASS",
        original_saved["value"] == 125000
        and len(store.list()) == 1,
    )

    # ---------------------------------------------------------
    # Read copy isolation
    # ---------------------------------------------------------

    read_copy = store.get(snapshot["snapshot_id"])
    read_copy["value"] = "MUTATED"

    stored_again = store.get(snapshot["snapshot_id"])

    ok(
        "EI_8211_READ_COPY_ISOLATION_PASS",
        stored_again["value"] == 125000,
    )

    # ---------------------------------------------------------
    # No update/delete
    # ---------------------------------------------------------

    ok(
        "EI_8211_NO_UPDATE_DELETE_PASS",
        not hasattr(store, "update")
        and not hasattr(store, "delete")
        and not hasattr(store, "replace")
        and not hasattr(store, "upsert"),
    )

    # ---------------------------------------------------------
    # Deterministic snapshot
    # ---------------------------------------------------------

    first_snapshot = create_kpi_snapshot(payload)
    second_snapshot = create_kpi_snapshot(deepcopy(payload))

    ok(
        "EI_8211_DETERMINISTIC_SNAPSHOT_PASS",
        first_snapshot == second_snapshot,
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable = base_payload()
    original = deepcopy(immutable)

    create_kpi_snapshot(immutable)

    ok(
        "EI_8211_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # ---------------------------------------------------------
    # No Phase 7 write
    # ---------------------------------------------------------

    import executive_kpi_snapshot as snapshot_module

    forbidden = (
        "write_phase7",
        "update_phase7",
        "save_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
    )

    ok(
        "EI_8211_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(snapshot_module, name)
            for name in forbidden
        ),
    )

    print("EI_8211_SNAPSHOT_GATE_PASS = True")


if __name__ == "__main__":
    main()
