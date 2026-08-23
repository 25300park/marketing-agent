from executive_decision_record_lineage import bind_decision_record_lineage
a=bind_decision_record_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_decision_record_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_81514_LINEAGE_GATE_PASS = True")