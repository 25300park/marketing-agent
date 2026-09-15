from production_security_rbac import evaluate_rbac
r=evaluate_rbac(role="QA",permission="QA_DECIDE",registry={"QA":["QA_DECIDE"]})
assert r["rbac_state"]=="AUTHORIZED"
r2=evaluate_rbac(role="QA",permission="CEO_APPROVE",registry={"QA":["QA_DECIDE"]})
assert r2["rbac_state"]=="DENIED"
print("PHASE14_TASK_03_RBAC = PASS")