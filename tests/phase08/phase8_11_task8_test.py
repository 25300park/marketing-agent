from executive_policy_retention import evaluate_retention
assert evaluate_retention(legal_hold=True,audit_required=False,age_days=100,minimum_retention_days=30)=="RETAIN"
assert evaluate_retention(legal_hold=False,audit_required=False,age_days=100,minimum_retention_days=30)=="PURGE_ELIGIBLE"
print("EI_8118_RETENTION_GATE_PASS = True")