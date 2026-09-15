from production_security_privilege_escalation import evaluate_privilege_escalation_guard
r=evaluate_privilege_escalation_guard(current_role="QA",requested_role="CEO",self_requested=True,explicit_grant=False)
assert r["escalation_state"]=="BLOCKED"
print("PHASE14_TASK_12_PRIVILEGE_ESCALATION = PASS")