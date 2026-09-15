from src.gates.executive_execution_verification_readiness import build_reconciliation_readiness
r=build_reconciliation_readiness(evidence_verified=True,state_verified=False,side_effects_verified=False,variance_detected=True)
assert r["readiness"]=="HUMAN_REVIEW_REQUIRED"
print("P914_TASK_14_READINESS = PASS")