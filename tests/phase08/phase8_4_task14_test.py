from executive_scenario_lineage import bind_scenario_lineage
a=bind_scenario_lineage(evidence_refs=["b","a"],lineage_status="VALID");b=bind_scenario_lineage(evidence_refs=["a","b"],lineage_status="VALID")
assert a==b and len(a["lineage_fingerprint"])==64
print("EI_8414_LINEAGE_GATE_PASS = True")