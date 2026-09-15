from src.orchestration.production_acceptance_dispatch import evaluate_agent_dispatch_scenario
r=evaluate_agent_dispatch_scenario(work_request_id="wr1",agent_resolved=True,eligible=True,dispatch_authorized=True)
assert r["acceptance_state"]=="PASS" and r["dispatch_state"]=="DISPATCHED"
print("PHASE17_TASK_04_DISPATCH = PASS")