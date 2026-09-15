from src.orchestration.runtime_execution_context_eligibility import bind_eligibility_decision
r=bind_eligibility_decision(eligibility_decision_id="ed1",eligibility_state="ELIGIBLE",immutable=True)
assert r["binding_state"]=="VALID"
print("P107_TASK_07_ELIGIBILITY = PASS")