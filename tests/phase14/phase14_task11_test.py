from production_security_rate_limit import evaluate_rate_limit_boundary
r=evaluate_rate_limit_boundary(identity_count=2,identity_limit=10,endpoint_count=3,endpoint_limit=20,privileged_action_count=1,privileged_action_limit=5)
assert r["rate_limit_state"]=="ALLOW"
r2=evaluate_rate_limit_boundary(identity_count=11,identity_limit=10,endpoint_count=3,endpoint_limit=20,privileged_action_count=1,privileged_action_limit=5)
assert r2["rate_limit_state"]=="BLOCKED"
print("PHASE14_TASK_11_RATE_LIMIT = PASS")