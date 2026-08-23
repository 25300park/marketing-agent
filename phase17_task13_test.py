from production_acceptance_delivery_closure import evaluate_delivery_reconciliation_closure_scenario
r=evaluate_delivery_reconciliation_closure_scenario(reconciliation_id="dr1",verification_pass=True,resource_consistent=True,authorization_consistent=True,execution_consistent=True)
assert r["acceptance_state"]=="PASS" and r["closure_state"]=="CLOSED"
r2=evaluate_delivery_reconciliation_closure_scenario(reconciliation_id="dr2",verification_pass=True,resource_consistent=False,authorization_consistent=True,execution_consistent=True)
assert r2["acceptance_state"]=="PASS" and r2["closure_state"]=="ATTENTION_REQUIRED"
print("PHASE17_TASK_13_CLOSURE = PASS")