from executive_policy_rollback_outcome import evaluate_rollback_outcome
assert evaluate_rollback_outcome(rollback_triggered=False,rollback_completed=False,rollback_evidence_count=0)["rollback_state"]=="NOT_REQUIRED"
assert evaluate_rollback_outcome(rollback_triggered=True,rollback_completed=True,rollback_evidence_count=1)["rollback_state"]=="ROLLED_BACK"
print("EI_8106_ROLLBACK_OUTCOME_GATE_PASS = True")