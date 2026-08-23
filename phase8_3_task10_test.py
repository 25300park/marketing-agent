from executive_decision_lineage import bind_decision_lineage
a=bind_decision_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_decision_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b
print("EI_8310_LINEAGE_GATE_PASS = True")