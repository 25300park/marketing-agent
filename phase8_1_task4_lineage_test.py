from copy import deepcopy

from executive_intelligence_lineage import (
    LINEAGE_FIELDS,
    LINEAGE_STATUSES,
    build_source_fingerprint,
    build_lineage,
    validate_lineage,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    required_fields = {
        "lineage_id",
        "source_phase",
        "source_domain",
        "source_record_id",
        "source_evidence_id",
        "source_fingerprint",
        "source_status",
        "observed_at",
        "captured_at",
        "lineage_status",
    }

    ok(
        "EI_804_LINEAGE_CONTRACT_PASS",
        set(LINEAGE_FIELDS) >= required_fields
        and LINEAGE_STATUSES == (
            "VALID",
            "MISSING",
            "BROKEN",
            "MISMATCH",
            "UNKNOWN",
        ),
    )

    source_payload = {
        "metric_id": "revenue",
        "metric_value": 125000,
        "status": "AVAILABLE",
    }

    source_payload_original = deepcopy(source_payload)

    fingerprint = build_source_fingerprint(
        source_phase="7-1",
        source_domain="LIVE_OUTCOME",
        source_record_id="live-001",
        source_evidence_id="evidence-001",
        source_payload=source_payload,
    )

    ok(
        "EI_804_SOURCE_PHASE_PASS",
        isinstance(fingerprint, str)
        and len(fingerprint) == 64,
    )

    lineage = build_lineage(
        source_phase="7-1",
        source_domain="LIVE_OUTCOME",
        source_record_id="live-001",
        source_evidence_id="evidence-001",
        source_payload=source_payload,
        source_status="AVAILABLE",
        observed_at="2026-08-21T09:00:00+00:00",
        captured_at="2026-08-21T10:00:00+00:00",
    )

    ok(
        "EI_804_SOURCE_DOMAIN_PASS",
        lineage["source_domain"] == "LIVE_OUTCOME",
    )

    ok(
        "EI_804_SOURCE_RECORD_ID_PASS",
        lineage["source_record_id"] == "live-001",
    )

    ok(
        "EI_804_SOURCE_EVIDENCE_ID_PASS",
        lineage["source_evidence_id"] == "evidence-001",
    )

    ok(
        "EI_804_FINGERPRINT_PASS",
        lineage["source_fingerprint"] == fingerprint,
    )

    fingerprint_2 = build_source_fingerprint(
        source_phase="7-1",
        source_domain="LIVE_OUTCOME",
        source_record_id="live-001",
        source_evidence_id="evidence-001",
        source_payload={
            "status": "AVAILABLE",
            "metric_value": 125000,
            "metric_id": "revenue",
        },
    )

    ok(
        "EI_804_DETERMINISTIC_FINGERPRINT_PASS",
        fingerprint == fingerprint_2,
    )

    valid = validate_lineage(
        lineage,
        source_payload=source_payload,
        source_exists=True,
    )

    ok(
        "EI_804_VALID_LINEAGE_PASS",
        valid["lineage_status"] == "VALID",
    )

    missing = build_lineage(
        source_phase="",
        source_domain="LIVE_OUTCOME",
        source_record_id="",
        source_evidence_id="evidence-001",
        source_payload=source_payload,
        source_status="AVAILABLE",
        observed_at="2026-08-21T09:00:00+00:00",
        captured_at="2026-08-21T10:00:00+00:00",
    )

    missing_result = validate_lineage(
        missing,
        source_payload=source_payload,
        source_exists=True,
    )

    ok(
        "EI_804_MISSING_LINEAGE_PASS",
        missing_result["lineage_status"] == "MISSING",
    )

    broken_result = validate_lineage(
        lineage,
        source_payload=source_payload,
        source_exists=False,
    )

    ok(
        "EI_804_BROKEN_LINEAGE_PASS",
        broken_result["lineage_status"] == "BROKEN",
    )

    changed_payload = {
        "metric_id": "revenue",
        "metric_value": 999999,
        "status": "AVAILABLE",
    }

    mismatch_result = validate_lineage(
        lineage,
        source_payload=changed_payload,
        source_exists=True,
    )

    ok(
        "EI_804_FINGERPRINT_MISMATCH_PASS",
        mismatch_result["lineage_status"] == "MISMATCH",
    )

    unknown = deepcopy(lineage)
    unknown["source_fingerprint"] = ""

    unknown_result = validate_lineage(
        unknown,
        source_payload=None,
        source_exists=True,
    )

    ok(
        "EI_804_UNKNOWN_LINEAGE_PASS",
        unknown_result["lineage_status"] == "UNKNOWN",
    )

    ok(
        "EI_804_SOURCE_IMMUTABILITY_PASS",
        source_payload == source_payload_original,
    )

    forbidden_methods = (
        "append",
        "save",
        "upsert",
        "replace",
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "override_authority",
    )

    import executive_intelligence_lineage as lineage_module

    ok(
        "EI_804_PHASE7_READ_ONLY_PASS",
        all(
            not hasattr(lineage_module, name)
            for name in forbidden_methods
        ),
    )

    repaired = validate_lineage(
        unknown,
        source_payload=None,
        source_exists=True,
    )

    ok(
        "EI_804_NO_SYNTHETIC_REPAIR_PASS",
        repaired["lineage_status"] == "UNKNOWN"
        and repaired["source_fingerprint"] == "",
    )

    print("EI_804_LINEAGE_GATE_PASS = True")


if __name__ == "__main__":
    main()
