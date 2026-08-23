from executive_recovery_authorization_manual import bind_manual_intervention
r=bind_manual_intervention(recovery_path="MANUAL_INTERVENTION",manual_intervention_required=True)
assert r["manual_intervention_bound"] is True
print("P916_TASK_07_MANUAL = PASS")