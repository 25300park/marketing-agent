from executive_execution_verification_escalation import build_human_review_escalation
r=build_human_review_escalation(reconciliation_state="RECONCILIATION_REQUIRED",reason="state mismatch")
assert r["human_review_required"] is True
print("P914_TASK_10_ESCALATION = PASS")