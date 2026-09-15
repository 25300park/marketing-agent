from src.ops.executive_adoption_evidence_validation import validate_adoption_evidence
assert validate_adoption_evidence(evidence_count=2,lineage_status="VALID",freshness="FRESH")=="VALID"
assert validate_adoption_evidence(evidence_count=0,lineage_status="VALID",freshness="FRESH")=="BROKEN"
print("EI_8103_EVIDENCE_GATE_PASS = True")