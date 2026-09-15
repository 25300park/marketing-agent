from src.orchestration.runtime_ceo_human_decision import intake_human_ceo_decision
r=intake_human_ceo_decision(decision="APPROVED",decision_origin="HUMAN_CEO",approver_id="user1",approver_authorized=True,decision_note="ok",decision_evidence_refs=["d1"],decided_at="t1")
assert r["intake_state"]=="VALID"
print("P1011_TASK_11_HUMAN_DECISION = PASS")