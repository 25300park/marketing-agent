from src.orchestration.runtime_controlled_dispatch_intake import intake_eligibility_decision
r=intake_eligibility_decision({"eligibility_decision_id":"ed1","runtime_request_id":"rr1","eligibility_state":"ELIGIBLE","immutable":True})
assert r["intake_state"]=="VALID"
print("P106_TASK_02_ELIGIBILITY_INTAKE = PASS")