# -*- coding: utf-8 -*-
from executive_decision_lineage import (
    build_decision_lineage,
    verify_decision_lineage,
)

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 9 LINEAGE INTEGRITY ===")

lineage = build_decision_lineage(
    decision_id="DEC-1",
    phase8_2_refs=["KPI-SNAPSHOT-1"],
    phase8_1_refs=["HEALTH-1", "READINESS-1"],
    phase7_refs=["EVIDENCE-7-1"],
    source_record_ids=["REC-1"],
    source_evidence_ids=["EV-1"],
    source_fingerprint="abc123",
)

require(lineage["status"] == "VALID", "EI_839_BUILD_VALID")
require(
    lineage["phase8_2_refs"] == ["KPI-SNAPSHOT-1"],
    "EI_839_PHASE8_2_REF",
)
require(
    lineage["phase8_1_refs"] == ["HEALTH-1", "READINESS-1"],
    "EI_839_PHASE8_1_REFS",
)
require(
    lineage["phase7_refs"] == ["EVIDENCE-7-1"],
    "EI_839_PHASE7_REF",
)

verified = verify_decision_lineage(
    lineage,
    expected_source_fingerprint="abc123",
)
require(verified["status"] == "VALID", "EI_839_VERIFY_VALID")

missing = build_decision_lineage(
    decision_id="DEC-2",
    phase8_2_refs=[],
    phase8_1_refs=["HEALTH-1"],
    phase7_refs=["EVIDENCE-7-1"],
    source_record_ids=["REC-1"],
    source_evidence_ids=["EV-1"],
    source_fingerprint="abc123",
)
require(missing["status"] == "BROKEN", "EI_839_MISSING_REQUIRED_REF")

mismatch = verify_decision_lineage(
    lineage,
    expected_source_fingerprint="different",
)
require(mismatch["status"] == "BROKEN", "EI_839_FINGERPRINT_MISMATCH")

copy_probe = build_decision_lineage(
    decision_id="DEC-3",
    phase8_2_refs=["KPI-1"],
    phase8_1_refs=["HEALTH-1"],
    phase7_refs=["EVIDENCE-1"],
    source_record_ids=["REC-1"],
    source_evidence_ids=["EV-1"],
    source_fingerprint="fp",
)
copy_probe["phase8_2_refs"].append("MUTATED")
copy_again = build_decision_lineage(
    decision_id="DEC-3",
    phase8_2_refs=["KPI-1"],
    phase8_1_refs=["HEALTH-1"],
    phase7_refs=["EVIDENCE-1"],
    source_record_ids=["REC-1"],
    source_evidence_ids=["EV-1"],
    source_fingerprint="fp",
)
require(
    copy_again["phase8_2_refs"] == ["KPI-1"],
    "EI_839_COPY_ISOLATION",
)

require(
    lineage["upstream_mutation_allowed"] is False,
    "EI_839_UPSTREAM_IMMUTABLE",
)
require(
    lineage["execution_authority"] == "NONE",
    "EI_839_NO_EXECUTION_AUTHORITY",
)

print("PHASE8_3_TASK9 = PASS")
