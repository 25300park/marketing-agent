from executive_recovery_governance_recommendation import build_recovery_recommendation
r=build_recovery_recommendation(options=["RETRY_CANDIDATE","ROLLBACK_CANDIDATE"],preferred="RETRY_CANDIDATE",reason="retry safe")
assert r["recommended_path"]=="RETRY_CANDIDATE" and r["auto_recovery"] is False
print("P915_TASK_12_RECOMMENDATION = PASS")