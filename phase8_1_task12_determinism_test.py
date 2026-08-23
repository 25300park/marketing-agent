from copy import deepcopy

from executive_intelligence_determinism import (
    DETERMINISM_VERSION,
    canonicalize,
    build_intelligence_fingerprint,
    verify_determinism,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_812_DETERMINISM_CONTRACT_PASS",
        DETERMINISM_VERSION == "EXECUTIVE_INTELLIGENCE_DETERMINISM/v1",
    )

    # ---------------------------------------------------------
    # Canonical dict order
    # ---------------------------------------------------------

    payload_a = {
        "metric_id": "revenue",
        "value": 125000,
        "status": "VALID",
    }

    payload_b = {
        "status": "VALID",
        "value": 125000,
        "metric_id": "revenue",
    }

    ok(
        "EI_812_CANONICAL_DICT_ORDER_PASS",
        canonicalize(payload_a) == canonicalize(payload_b),
    )

    # ---------------------------------------------------------
    # Nested dict order
    # ---------------------------------------------------------

    nested_a = {
        "metric": {
            "id": "revenue",
            "detail": {
                "unit": "PHP",
                "value": 125000,
            },
        },
        "status": "VALID",
    }

    nested_b = {
        "status": "VALID",
        "metric": {
            "detail": {
                "value": 125000,
                "unit": "PHP",
            },
            "id": "revenue",
        },
    }

    ok(
        "EI_812_CANONICAL_NESTED_ORDER_PASS",
        canonicalize(nested_a) == canonicalize(nested_b),
    )

    # ---------------------------------------------------------
    # Same input = same fingerprint
    # ---------------------------------------------------------

    fp_a = build_intelligence_fingerprint(payload_a)
    fp_b = build_intelligence_fingerprint(payload_b)

    ok(
        "EI_812_SAME_INPUT_SAME_FINGERPRINT_PASS",
        fp_a == fp_b,
    )

    # ---------------------------------------------------------
    # Changed value = different fingerprint
    # ---------------------------------------------------------

    changed = dict(payload_a)
    changed["value"] = 130000

    fp_changed = build_intelligence_fingerprint(changed)

    ok(
        "EI_812_CHANGED_VALUE_DIFFERENT_FINGERPRINT_PASS",
        fp_changed != fp_a,
    )

    # ---------------------------------------------------------
    # None != Zero
    # ---------------------------------------------------------

    none_payload = {
        "metric_id": "revenue",
        "value": None,
    }

    zero_payload = {
        "metric_id": "revenue",
        "value": 0,
    }

    ok(
        "EI_812_NONE_NOT_ZERO_PASS",
        build_intelligence_fingerprint(none_payload)
        != build_intelligence_fingerprint(zero_payload),
    )

    # ---------------------------------------------------------
    # UNKNOWN != Zero
    # ---------------------------------------------------------

    unknown_payload = {
        "metric_id": "revenue",
        "value": "UNKNOWN",
    }

    ok(
        "EI_812_UNKNOWN_NOT_ZERO_PASS",
        build_intelligence_fingerprint(unknown_payload)
        != build_intelligence_fingerprint(zero_payload),
    )

    # ---------------------------------------------------------
    # List order preserved
    # ---------------------------------------------------------

    list_a = {
        "sources": ["7-1", "7-2", "7-3"],
    }

    list_b = {
        "sources": ["7-3", "7-2", "7-1"],
    }

    ok(
        "EI_812_LIST_ORDER_PRESERVED_PASS",
        build_intelligence_fingerprint(list_a)
        != build_intelligence_fingerprint(list_b),
    )

    # ---------------------------------------------------------
    # Fixed time determinism
    # ---------------------------------------------------------

    timed_a = {
        "metric_id": "revenue",
        "evaluated_at": "2026-08-23T01:00:00+00:00",
        "value": 125000,
    }

    timed_b = deepcopy(timed_a)

    ok(
        "EI_812_FIXED_TIME_DETERMINISM_PASS",
        build_intelligence_fingerprint(timed_a)
        == build_intelligence_fingerprint(timed_b),
    )

    # ---------------------------------------------------------
    # Lineage fingerprint binding
    # ---------------------------------------------------------

    lineage_a = {
        "lineage_id": "lineage-001",
        "source_fingerprint": "a" * 64,
    }

    lineage_b = {
        "lineage_id": "lineage-001",
        "source_fingerprint": "b" * 64,
    }

    ok(
        "EI_812_LINEAGE_FINGERPRINT_BINDING_PASS",
        build_intelligence_fingerprint(lineage_a)
        != build_intelligence_fingerprint(lineage_b),
    )

    # ---------------------------------------------------------
    # Snapshot fingerprint binding
    # ---------------------------------------------------------

    snapshot_a = {
        "snapshot_id": "snapshot-001",
        "evidence_fingerprint": "a" * 64,
    }

    snapshot_b = {
        "snapshot_id": "snapshot-001",
        "evidence_fingerprint": "b" * 64,
    }

    ok(
        "EI_812_SNAPSHOT_FINGERPRINT_BINDING_PASS",
        build_intelligence_fingerprint(snapshot_a)
        != build_intelligence_fingerprint(snapshot_b),
    )

    # ---------------------------------------------------------
    # Readiness result determinism
    # ---------------------------------------------------------

    readiness_a = {
        "readiness": "READY",
        "reason": "READY_WITH_VALID_EXECUTIVE_DATA",
        "evaluated_at": "2026-08-23T01:00:00+00:00",
    }

    readiness_b = {
        "evaluated_at": "2026-08-23T01:00:00+00:00",
        "reason": "READY_WITH_VALID_EXECUTIVE_DATA",
        "readiness": "READY",
    }

    ok(
        "EI_812_READINESS_RESULT_DETERMINISM_PASS",
        build_intelligence_fingerprint(readiness_a)
        == build_intelligence_fingerprint(readiness_b),
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable_input = {
        "metric_id": "revenue",
        "nested": {
            "value": 125000,
        },
    }

    original = deepcopy(immutable_input)

    canonicalize(immutable_input)
    build_intelligence_fingerprint(immutable_input)

    ok(
        "EI_812_INPUT_IMMUTABILITY_PASS",
        immutable_input == original,
    )

    # ---------------------------------------------------------
    # No randomness
    # ---------------------------------------------------------

    repeated = [
        build_intelligence_fingerprint(payload_a)
        for _ in range(5)
    ]

    ok(
        "EI_812_NO_RANDOMNESS_PASS",
        len(set(repeated)) == 1,
    )

    # ---------------------------------------------------------
    # No runtime time drift
    # ---------------------------------------------------------

    stable_payload = {
        "metric_id": "revenue",
        "value": 125000,
        "evaluated_at": "2026-08-23T01:00:00+00:00",
    }

    drift_a = build_intelligence_fingerprint(stable_payload)
    drift_b = build_intelligence_fingerprint(stable_payload)

    ok(
        "EI_812_NO_RUNTIME_TIME_DRIFT_PASS",
        drift_a == drift_b,
    )

    # ---------------------------------------------------------
    # SHA-256
    # ---------------------------------------------------------

    ok(
        "EI_812_SHA256_FINGERPRINT_PASS",
        isinstance(fp_a, str)
        and len(fp_a) == 64
        and all(
            char in "0123456789abcdef"
            for char in fp_a
        ),
    )

    # ---------------------------------------------------------
    # Determinism verifier
    # ---------------------------------------------------------

    verification = verify_determinism(
        payload_a,
        payload_b,
    )

    ok(
        "EI_812_VERIFY_DETERMINISM_PASS",
        verification["deterministic"] is True
        and verification["fingerprint_a"]
        == verification["fingerprint_b"],
    )

    print("EI_812_DETERMINISM_GATE_PASS = True")


if __name__ == "__main__":
    main()
