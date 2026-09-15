from executive_decision_rejection_record import build_rejection_record
r=build_rejection_record(decision_id="d1",rejected_option_id="o2",reason="Higher risk",evidence_refs=["b","a"])
assert r["rejected_option_id"]=="o2" and r["evidence_refs"]==["a","b"]
print("EI_8158_REJECTION_RECORD_GATE_PASS = True")