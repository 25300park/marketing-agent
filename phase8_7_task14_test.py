from executive_learning_lineage import bind_learning_lineage
a=bind_learning_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_learning_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_8714_LINEAGE_GATE_PASS = True")