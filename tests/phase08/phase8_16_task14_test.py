from executive_decision_outcome_lineage import bind_decision_outcome_lineage
a=bind_decision_outcome_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_decision_outcome_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_81614_LINEAGE_GATE_PASS = True")