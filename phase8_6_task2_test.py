from executive_decision_record import build_decision_record
r=build_decision_record(decision_id="d1",portfolio_item_id="p1",decision_state="APPROVED_FOR_MANUAL_ACTION",expected_outcomes={},evidence_refs=["b","a","a"],decided_at="2026-08-23")
assert r["execution_authority"]=="HUMAN_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_862_DECISION_RECORD_GATE_PASS = True")