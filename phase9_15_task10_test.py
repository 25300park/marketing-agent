from executive_recovery_governance_options import build_recovery_options
r=build_recovery_options(retry_eligible=True,rollback_eligible=True,manual_intervention_required=False)
assert "RETRY_CANDIDATE" in r["options"] and "ROLLBACK_CANDIDATE" in r["options"]
print("P915_TASK_10_OPTIONS = PASS")