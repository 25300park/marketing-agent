from executive_policy_archive_lineage import bind_archive_lineage
a=bind_archive_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_archive_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_81114_LINEAGE_GATE_PASS = True")