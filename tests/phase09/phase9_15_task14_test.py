from src.gates.executive_recovery_governance_readiness import build_recovery_decision_readiness
r=build_recovery_decision_readiness(classified=True,severity_assessed=True,recoverability_assessed=True,options_present=True,evidence_present=True,human_review_required=True)
assert r["readiness"]=="READY_FOR_HUMAN_REVIEW"
print("P915_TASK_14_READINESS = PASS")