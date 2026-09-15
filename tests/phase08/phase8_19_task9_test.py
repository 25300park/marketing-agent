from executive_corrective_governance_rejection import build_rejected_corrective_action_record
r=build_rejected_corrective_action_record(record_id="cr1",rejected_action_id="ca2",reason="Higher risk",evidence_refs=["b","a"])
assert r["rejected_action_id"]=="ca2" and r["evidence_refs"]==["a","b"]
print("EI_8199_REJECTION_GATE_PASS = True")