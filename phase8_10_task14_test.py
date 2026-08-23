from executive_policy_outcome_lineage import bind_policy_outcome_lineage
a=bind_policy_outcome_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_policy_outcome_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_81014_LINEAGE_GATE_PASS = True")