from executive_execution_verification_reconciliation import build_reconciliation_view
r=build_reconciliation_view(execution_id="x1",expected={"state":"PAUSED"},actual={"state":"ACTIVE"},variance={"detected":True})
assert r["read_only"] is True
print("P914_TASK_11_RECONCILIATION_VIEW = PASS")