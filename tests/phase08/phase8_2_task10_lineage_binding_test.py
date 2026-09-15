from copy import deepcopy

from executive_kpi_lineage_binding import (
    LINEAGE_BINDING_VERSION,
    LINEAGE_STATES,
    build_source_fingerprint,
    bind_kpi_lineage,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_8210_LINEAGE_BINDING_CONTRACT_PASS",
        LINEAGE_BINDING_VERSION
        == "EXECUTIVE_KPI_LINEAGE_BINDING/v1"
        and LINEAGE_STATES == (
            "VALID",
            "UNKNOWN",
            "BROKEN",
            "MISMATCH",
        ),
    )

    # ---------------------------------------------------------
    # Single source
    # ---------------------------------------------------------

    evidence = {
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_record_id": "record-001",
        "source_evidence_id": "evidence-001",
        "metric_id": "revenue",
        "value": 125000,
    }

    fingerprint = build_source_fingerprint(evidence)

    binding = {
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_record_id": "record-001",
        "source_evidence_id": "evidence-001",
        "expected_fingerprint": fingerprint,
        "evidence": evidence,
        "source_refs": ["7-1:record-001"],
    }

    result = bind_kpi_lineage(
        kpi_id="revenue",
        source_bindings=[binding],
    )

    ok(
        "EI_8210_SINGLE_SOURCE_BINDING_PASS",
        result["kpi_id"] == "revenue"
        and len(result["source_bindings"]) == 1,
    )

    ok(
        "EI_8210_VALID_LINEAGE_PASS",
        result["lineage_status"] == "VALID",
    )

    # ---------------------------------------------------------
    # Multi-source
    # ---------------------------------------------------------

    revenue_evidence = {
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_record_id": "revenue-001",
        "source_evidence_id": "revenue-evidence-001",
        "metric_id": "revenue",
        "value": 500000,
    }

    spend_evidence = {
        "source_phase": "7-8",
        "source_domain": "BUDGET_RESOURCE",
        "source_record_id": "spend-001",
        "source_evidence_id": "spend-evidence-001",
        "metric_id": "spend",
        "value": 100000,
    }

    multi = [
        {
            "source_phase": "7-1",
            "source_domain": "LIVE_OUTCOME",
            "source_record_id": "revenue-001",
            "source_evidence_id": "revenue-evidence-001",
            "expected_fingerprint": build_source_fingerprint(
                revenue_evidence
            ),
            "evidence": revenue_evidence,
            "source_refs": ["7-1:revenue-001"],
        },
        {
            "source_phase": "7-8",
            "source_domain": "BUDGET_RESOURCE",
            "source_record_id": "spend-001",
            "source_evidence_id": "spend-evidence-001",
            "expected_fingerprint": build_source_fingerprint(
                spend_evidence
            ),
            "evidence": spend_evidence,
            "source_refs": ["7-8:spend-001"],
        },
    ]

    multi_result = bind_kpi_lineage(
        kpi_id="roas",
        source_bindings=multi,
    )

    ok(
        "EI_8210_MULTI_SOURCE_BINDING_PASS",
        len(multi_result["source_bindings"]) == 2
        and multi_result["lineage_status"] == "VALID",
    )

    ok(
        "EI_8210_DERIVED_KPI_BINDING_PASS",
        multi_result["kpi_id"] == "roas"
        and {
            item["source_phase"]
            for item in multi_result["source_bindings"]
        }
        == {"7-1", "7-8"},
    )

    # ---------------------------------------------------------
    # Unknown evidence
    # ---------------------------------------------------------

    unknown_binding = {
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_record_id": "record-unknown",
        "source_evidence_id": None,
        "expected_fingerprint": None,
        "evidence": None,
        "source_refs": ["7-1:record-unknown"],
    }

    unknown_result = bind_kpi_lineage(
        kpi_id="revenue",
        source_bindings=[unknown_binding],
    )

    ok(
        "EI_8210_UNKNOWN_EVIDENCE_PASS",
        unknown_result["lineage_status"] == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Broken lineage
    # ---------------------------------------------------------

    broken_binding = {
        "source_phase": "7-1",
        "source_domain": "LIVE_OUTCOME",
        "source_record_id": None,
        "source_evidence_id": "evidence-broken",
        "expected_fingerprint": "a" * 64,
        "evidence": {
            "metric_id": "revenue",
            "value": 100,
        },
        "source_refs": ["7-1:broken"],
    }

    broken_result = bind_kpi_lineage(
        kpi_id="revenue",
        source_bindings=[broken_binding],
    )

    ok(
        "EI_8210_BROKEN_LINEAGE_PASS",
        broken_result["lineage_status"] == "BROKEN",
    )

    # ---------------------------------------------------------
    # Fingerprint mismatch
    # ---------------------------------------------------------

    mismatch_binding = deepcopy(binding)
    mismatch_binding["expected_fingerprint"] = "b" * 64

    mismatch_result = bind_kpi_lineage(
        kpi_id="revenue",
        source_bindings=[mismatch_binding],
    )

    ok(
        "EI_8210_FINGERPRINT_MISMATCH_PASS",
        mismatch_result["lineage_status"] == "MISMATCH",
    )

    # ---------------------------------------------------------
    # Source refs
    # ---------------------------------------------------------

    ok(
        "EI_8210_SOURCE_REF_COMBINATION_PASS",
        multi_result["combined_source_refs"] == [
            "7-1:revenue-001",
            "7-8:spend-001",
        ],
    )

    duplicate_refs = deepcopy(multi)
    duplicate_refs[0]["source_refs"] = ["same-source"]
    duplicate_refs[1]["source_refs"] = ["same-source"]

    duplicate_result = bind_kpi_lineage(
        kpi_id="roas",
        source_bindings=duplicate_refs,
    )

    ok(
        "EI_8210_SOURCE_REF_DEDUPLICATION_PASS",
        duplicate_result["combined_source_refs"]
        == ["same-source"],
    )

    # ---------------------------------------------------------
    # Deterministic fingerprint
    # ---------------------------------------------------------

    fp_a = build_source_fingerprint(evidence)
    fp_b = build_source_fingerprint(deepcopy(evidence))

    ok(
        "EI_8210_DETERMINISTIC_FINGERPRINT_PASS",
        fp_a == fp_b
        and len(fp_a) == 64,
    )

    changed_evidence = deepcopy(evidence)
    changed_evidence["value"] = 130000

    ok(
        "EI_8210_CHANGED_EVIDENCE_FINGERPRINT_PASS",
        build_source_fingerprint(changed_evidence)
        != fp_a,
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable = deepcopy(multi)
    original = deepcopy(immutable)

    bind_kpi_lineage(
        kpi_id="roas",
        source_bindings=immutable,
    )

    ok(
        "EI_8210_INPUT_IMMUTABILITY_PASS",
        immutable == original,
    )

    # ---------------------------------------------------------
    # No synthetic repair / inference
    # ---------------------------------------------------------

    ok(
        "EI_8210_NO_SYNTHETIC_REPAIR_PASS",
        broken_result["lineage_status"] == "BROKEN"
        and broken_result["source_bindings"][0][
            "source_record_id"
        ]
        is None,
    )

    ok(
        "EI_8210_NO_SOURCE_INFERENCE_PASS",
        unknown_result["lineage_status"] == "UNKNOWN"
        and unknown_result["source_bindings"][0][
            "source_evidence_id"
        ]
        is None,
    )

    # ---------------------------------------------------------
    # Precedence
    # ---------------------------------------------------------

    mixed = bind_kpi_lineage(
        kpi_id="mixed",
        source_bindings=[
            unknown_binding,
            broken_binding,
            mismatch_binding,
        ],
    )

    ok(
        "EI_8210_PRECEDENCE_PASS",
        mixed["lineage_status"] == "MISMATCH",
    )

    # ---------------------------------------------------------
    # No Phase 7 write
    # ---------------------------------------------------------

    import executive_kpi_lineage_binding as lineage_module

    forbidden = (
        "write_phase7",
        "update_phase7",
        "save_phase7",
        "repair_phase7",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
    )

    ok(
        "EI_8210_NO_PHASE7_WRITE_PASS",
        all(
            not hasattr(lineage_module, name)
            for name in forbidden
        ),
    )

    print("EI_8210_LINEAGE_BINDING_GATE_PASS = True")


if __name__ == "__main__":
    main()
