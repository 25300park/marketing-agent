from executive_recovery_closure_eligibility import evaluate_closure_eligibility
r=evaluate_closure_eligibility(recovery_verified=True,resolution_state="RESOLVED",objective_state="ACHIEVED",critical_variance=False,residual_risk="LOW",side_effects_acceptable=True,evidence_complete=True,pending_recovery=False,pending_corrective_action=False)
assert r["closure_eligible"] is True
print("P918_TASK_11_ELIGIBILITY = PASS")