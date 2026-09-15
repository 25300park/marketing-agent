from executive_learning_record import build_learning_record
r=build_learning_record(learning_id="l1",decision_id="d1",outcome_state="OFF_TRACK",variance_level="HIGH",evidence_refs=["b","a","a"])
assert r["evidence_refs"]==["a","b"]
print("EI_872_LEARNING_RECORD_GATE_PASS = True")