from executive_human_decision_record import build_human_decision_record
r=build_human_decision_record(decision_id="d1",validation_id="v1",selected_option_id="o1",decision_state="RECORDED",decided_by_role="CEO",decided_at="2026-08-23",evidence_refs=["b","a","a"])
assert r["decision_origin"]=="HUMAN_MANUAL" and r["evidence_refs"]==["a","b"]
print("EI_8152_DECISION_RECORD_GATE_PASS = True")