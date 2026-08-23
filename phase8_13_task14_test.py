from executive_advisory_lineage import bind_advisory_lineage
a=bind_advisory_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_advisory_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_81314_LINEAGE_GATE_PASS = True")