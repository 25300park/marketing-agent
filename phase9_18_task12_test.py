from executive_recovery_closure_reopen import assess_reopen_or_escalation
r=assess_reopen_or_escalation(closure_eligible=False,resolution_class="UNRESOLVED",residual_risk="HIGH")
assert r["reopen_or_escalation_required"] is True
print("P918_TASK_12_REOPEN = PASS")