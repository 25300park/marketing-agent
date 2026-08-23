from executive_recovery_governance_manual_intervention import assess_manual_intervention_requirement
r=assess_manual_intervention_requirement(recoverability="MANUAL_ONLY",severity="CRITICAL")
assert r["manual_intervention_required"] is True
print("P915_TASK_09_MANUAL = PASS")