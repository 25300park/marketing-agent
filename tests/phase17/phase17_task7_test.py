from production_acceptance_ceo_approval import evaluate_ceo_approval_scenario
r=evaluate_ceo_approval_scenario(ceo_approval_id="ca1",decision="APPROVED",ceo_authorized=True,qa_pass=True)
assert r["acceptance_state"]=="PASS" and r["next_stage_allowed"] is True
r2=evaluate_ceo_approval_scenario(ceo_approval_id="ca2",decision="REJECTED",ceo_authorized=True,qa_pass=True)
assert r2["acceptance_state"]=="PASS" and r2["next_stage_allowed"] is False
print("PHASE17_TASK_07_CEO_APPROVAL = PASS")