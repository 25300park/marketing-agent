from production_acceptance_qa import evaluate_qa_scenario
r=evaluate_qa_scenario(qa_record_id="qa1",qa_decision="PASS",qa_authorized=True)
assert r["acceptance_state"]=="PASS" and r["next_stage_allowed"] is True
r2=evaluate_qa_scenario(qa_record_id="qa2",qa_decision="FAIL",qa_authorized=True)
assert r2["acceptance_state"]=="PASS" and r2["next_stage_allowed"] is False
print("PHASE17_TASK_06_QA = PASS")