from executive_adoption_lineage import bind_adoption_lineage
a=bind_adoption_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_adoption_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_8914_LINEAGE_GATE_PASS = True")