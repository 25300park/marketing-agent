from operations_console_rbac import evaluate_console_visibility
r=evaluate_console_visibility(role="QA",section="QA",permission=True)
assert r["visibility_state"]=="AUTHORIZED"
r2=evaluate_console_visibility(role="QA",section="CEO",permission=False)
assert r2["visibility_state"]=="DENIED"
print("PHASE16_TASK_15_RBAC = PASS")