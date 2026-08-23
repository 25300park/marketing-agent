from production_acceptance_security import evaluate_security_denial_scenario
r=evaluate_security_denial_scenario(action="CEO_APPROVE",authorized=False,state_mutated=False,bypass_used=False,audit_recorded=True)
assert r["acceptance_state"]=="PASS" and r["security_state"]=="DENIED"
print("PHASE17_TASK_15_SECURITY = PASS")