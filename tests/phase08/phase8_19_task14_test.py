from executive_corrective_governance_lineage import bind_corrective_governance_lineage
a=bind_corrective_governance_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_corrective_governance_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_81914_LINEAGE_GATE_PASS = True")