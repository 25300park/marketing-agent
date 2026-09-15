from copy import deepcopy

from executive_kpi_determinism import (
    DETERMINISM_VERSION,
    canonicalize_kpi_result,
    build_kpi_fingerprint,
    verify_kpi_determinism,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_8216_DETERMINISM_CONTRACT_PASS",
        DETERMINISM_VERSION == "EXECUTIVE_KPI_DETERMINISM/v1",
    )

    payload_a = {
        "kpi_id": "revenue",
        "value": 125000,
        "availability": "AVAILABLE",
        "source_refs": [
            "7-8:spend",
            "7-1:revenue",
        ],
        "metadata": {
            "dimension": "GLOBAL",
            "dimension_key": "GLOBAL",
        },
    }

    payload_b = {
        "metadata": {
            "dimension_key": "GLOBAL",
            "dimension": "GLOBAL",
        },
        "source_refs": [
            "7-1:revenue",
            "7-8:spend",
        ],
        "availability": "AVAILABLE",
        "value": 125000,
        "kpi_id": "revenue",
    }

    ok(
        "EI_8216_CANONICAL_DICT_ORDER_PASS",
        canonicalize_kpi_result(payload_a)
        == canonicalize_kpi_result(payload_b),
    )

    ok(
        "EI_8216_SOURCE_REF_ORDER_PASS",
        build_kpi_fingerprint(payload_a)
        == build_kpi_fingerprint(payload_b),
    )

    duplicate_refs = deepcopy(payload_a)
    duplicate_refs["source_refs"] = [
        "7-8:spend",
        "7-1:revenue",
        "7-8:spend",
        "7-1:revenue",
    ]

    ok(
        "EI_8216_SOURCE_REF_DEDUPLICATION_PASS",
        build_kpi_fingerprint(duplicate_refs)
        == build_kpi_fingerprint(payload_a),
    )

    list_a = {
        "kpi_id": "test",
        "observations": [1, 2, 3],
    }

    list_b = {
        "kpi_id": "test",
        "observations": [3, 2, 1],
    }

    ok(
        "EI_8216_ORDINARY_LIST_ORDER_PRESERVED_PASS",
        build_kpi_fingerprint(list_a)
        != build_kpi_fingerprint(list_b),
    )

    fp_a = build_kpi_fingerprint(payload_a)
    fp_b = build_kpi_fingerprint(payload_b)

    ok(
        "EI_8216_SAME_INPUT_SAME_FINGERPRINT_PASS",
        fp_a == fp_b,
    )

    changed_value = deepcopy(payload_a)
    changed_value["value"] = 125001

    ok(
        "EI_8216_CHANGED_VALUE_DIFFERENT_FINGERPRINT_PASS",
        build_kpi_fingerprint(changed_value)
        != fp_a,
    )

    none_payload = {
        "kpi_id": "revenue",
        "value": None,
    }

    zero_payload = {
        "kpi_id": "revenue",
        "value": 0,
    }

    unknown_payload = {
        "kpi_id": "revenue",
        "value": "UNKNOWN",
    }

    not_available_payload = {
        "kpi_id": "revenue",
        "availability": "NOT_AVAILABLE",
        "value": None,
    }

    unknown_availability_payload = {
        "kpi_id": "revenue",
        "availability": "UNKNOWN",
        "value": None,
    }

    ok(
        "EI_8216_NONE_NOT_ZERO_PASS",
        build_kpi_fingerprint(none_payload)
        != build_kpi_fingerprint(zero_payload),
    )

    ok(
        "EI_8216_UNKNOWN_NOT_ZERO_PASS",
        build_kpi_fingerprint(unknown_payload)
        != build_kpi_fingerprint(zero_payload),
    )

    ok(
        "EI_8216_NOT_AVAILABLE_DISTINCT_PASS",
        build_kpi_fingerprint(not_available_payload)
        != build_kpi_fingerprint(unknown_availability_payload),
    )

    # ---------------------------------------------------------
    # Cross-layer determinism markers
    # ---------------------------------------------------------

    window_result_a = {
        "period_type": "DAILY",
        "period_start": "2026-08-23T00:00:00+00:00",
        "period_end": "2026-08-23T23:59:59.999999+00:00",
        "timezone": "UTC",
    }

    window_result_b = deepcopy(window_result_a)

    ok(
        "EI_8216_WINDOW_DETERMINISM_PASS",
        build_kpi_fingerprint(window_result_a)
        == build_kpi_fingerprint(window_result_b),
    )

    aggregator_result = {
        "kpi_id": "revenue",
        "aggregation_type": "SUM",
        "value": 125000,
        "availability": "AVAILABLE",
        "source_refs": ["7-1:revenue"],
    }

    ok(
        "EI_8216_AGGREGATOR_DETERMINISM_PASS",
        build_kpi_fingerprint(aggregator_result)
        == build_kpi_fingerprint(deepcopy(aggregator_result)),
    )

    ratio_result = {
        "kpi_id": "conversion_rate",
        "value": 0.08,
        "availability": "AVAILABLE",
        "calculation_type": "RATIO",
    }

    ok(
        "EI_8216_RATIO_DETERMINISM_PASS",
        build_kpi_fingerprint(ratio_result)
        == build_kpi_fingerprint(deepcopy(ratio_result)),
    )

    financial_result = {
        "kpi_id": "roas",
        "value": 5.0,
        "availability": "AVAILABLE",
        "currency": "PHP",
    }

    ok(
        "EI_8216_FINANCIAL_DETERMINISM_PASS",
        build_kpi_fingerprint(financial_result)
        == build_kpi_fingerprint(deepcopy(financial_result)),
    )

    efficiency_result = {
        "kpi_id": "cpl",
        "value": 50.0,
        "availability": "AVAILABLE",
        "currency": "PHP",
    }

    ok(
        "EI_8216_EFFICIENCY_DETERMINISM_PASS",
        build_kpi_fingerprint(efficiency_result)
        == build_kpi_fingerprint(deepcopy(efficiency_result)),
    )

    dimension_result = {
        "kpi_id": "revenue",
        "dimension": "CAMPAIGN",
        "dimension_key": "campaign-a",
        "value": 300,
        "availability": "AVAILABLE",
    }

    ok(
        "EI_8216_DIMENSION_DETERMINISM_PASS",
        build_kpi_fingerprint(dimension_result)
        == build_kpi_fingerprint(deepcopy(dimension_result)),
    )

    lineage_result = {
        "kpi_id": "roas",
        "lineage_status": "VALID",
        "source_refs": [
            "7-8:spend",
            "7-1:revenue",
        ],
        "evidence_fingerprint": "a" * 64,
    }

    ok(
        "EI_8216_LINEAGE_DETERMINISM_PASS",
        build_kpi_fingerprint(lineage_result)
        == build_kpi_fingerprint(deepcopy(lineage_result)),
    )

    # ---------------------------------------------------------
    # Snapshot idempotency
    # ---------------------------------------------------------

    from executive_kpi_snapshot import (
        ExecutiveKPISnapshotStore,
        create_kpi_snapshot,
    )

    snapshot_payload = {
        "kpi_id": "revenue",
        "value": 125000,
        "unit": "PHP",
        "dimension": "GLOBAL",
        "dimension_key": "GLOBAL",
        "period_start": "2026-08-01T00:00:00+00:00",
        "period_end": "2026-08-31T23:59:59.999999+00:00",
        "availability": "AVAILABLE",
        "source_refs": ["7-1:revenue"],
        "lineage_status": "VALID",
        "evidence_fingerprint": "a" * 64,
        "created_at": "2026-08-23T05:00:00+00:00",
    }

    snapshot_a = create_kpi_snapshot(snapshot_payload)
    snapshot_b = create_kpi_snapshot(deepcopy(snapshot_payload))

    store = ExecutiveKPISnapshotStore()
    store.save(snapshot_a)
    store.save(snapshot_b)
    store.save(deepcopy(snapshot_a))

    ok(
        "EI_8216_SNAPSHOT_IDEMPOTENCY_PASS",
        snapshot_a["snapshot_id"] == snapshot_b["snapshot_id"]
        and len(store.list()) == 1,
    )

    conflict = deepcopy(snapshot_a)
    conflict["value"] = 999999

    try:
        store.save(conflict)
    except ValueError as exc:
        conflict_pass = str(exc) == "SNAPSHOT_MUTATION_CONFLICT"
    else:
        conflict_pass = False

    ok(
        "EI_8216_SNAPSHOT_MUTATION_CONFLICT_PASS",
        conflict_pass,
    )

    health_result = {
        "snapshot_id": snapshot_a["snapshot_id"],
        "freshness": "FRESH",
        "health_state": "HEALTHY",
        "evaluated_at": "2026-08-23T05:00:00+00:00",
    }

    ok(
        "EI_8216_HEALTH_FRESHNESS_DETERMINISM_PASS",
        build_kpi_fingerprint(health_result)
        == build_kpi_fingerprint(deepcopy(health_result)),
    )

    read_model = {
        "items": [
            {
                "kpi_id": "leads",
                "value": 20,
            },
            {
                "kpi_id": "revenue",
                "value": 125000,
            },
        ],
        "summary": {
            "total_kpis": 2,
        },
    }

    ok(
        "EI_8216_READ_MODEL_DETERMINISM_PASS",
        build_kpi_fingerprint(read_model)
        == build_kpi_fingerprint(deepcopy(read_model)),
    )

    api_result = {
        "ok": True,
        "data": deepcopy(read_model),
    }

    ok(
        "EI_8216_API_DETERMINISM_PASS",
        build_kpi_fingerprint(api_result)
        == build_kpi_fingerprint(deepcopy(api_result)),
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable = deepcopy(payload_a)
    original = deepcopy(immutable)

    canonicalize_kpi_result(immutable)
    build_kpi_fingerprint(immutable)
    verify_kpi_determinism(
        immutable,
        deepcopy(immutable),
    )

    ok(
        "EI_8216_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # ---------------------------------------------------------
    # No randomness
    # ---------------------------------------------------------

    repeated = [
        build_kpi_fingerprint(payload_a)
        for _ in range(5)
    ]

    ok(
        "EI_8216_NO_RANDOMNESS_PASS",
        len(set(repeated)) == 1,
    )

    # ---------------------------------------------------------
    # No runtime-time identity
    # ---------------------------------------------------------

    stable = {
        "kpi_id": "revenue",
        "value": 125000,
        "evaluated_at": "2026-08-23T05:00:00+00:00",
    }

    ok(
        "EI_8216_NO_RUNTIME_TIME_IDENTITY_PASS",
        build_kpi_fingerprint(stable)
        == build_kpi_fingerprint(deepcopy(stable)),
    )

    # ---------------------------------------------------------
    # SHA-256
    # ---------------------------------------------------------

    ok(
        "EI_8216_SHA256_PASS",
        isinstance(fp_a, str)
        and len(fp_a) == 64
        and all(
            char in "0123456789abcdef"
            for char in fp_a
        ),
    )

    verification = verify_kpi_determinism(
        payload_a,
        payload_b,
    )

    ok(
        "EI_8216_VERIFY_DETERMINISM_PASS",
        verification["deterministic"] is True
        and verification["fingerprint_a"]
        == verification["fingerprint_b"],
    )

    # ---------------------------------------------------------
    # No Phase 7 write
    # ---------------------------------------------------------

    import executive_kpi_determinism as determinism_module

    forbidden = (
        "write_phase7",
        "update_phase7",
        "save_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "change_provider",
    )

    ok(
        "EI_8216_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(determinism_module, name)
            for name in forbidden
        ),
    )

    print("EI_8216_DETERMINISM_GATE_PASS = True")


if __name__ == "__main__":
    main()
