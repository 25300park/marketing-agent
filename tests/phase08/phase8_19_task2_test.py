from executive_corrective_decision_record_entry import build_corrective_decision_record
r=build_corrective_decision_record(record_id="cr1",corrective_decision_id="cd1",decision_state="APPROVED",decided_by_role="CEO",decided_at="2026-08-23",evidence_refs=["b","a","a"])
assert r["decision_origin"]=="HUMAN_MANUAL" and r["evidence_refs"]==["a","b"]
print("EI_8192_DECISION_RECORD_GATE_PASS = True")