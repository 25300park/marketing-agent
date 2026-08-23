from production_security_admin_boundary import evaluate_admin_access_boundary
r=evaluate_admin_access_boundary(role="ADMIN",admin_permission=True,requested_action="READ_AUDIT")
assert r["admin_boundary_state"]=="AUTHORIZED"
r2=evaluate_admin_access_boundary(role="ADMIN",admin_permission=True,requested_action="PUBLISH_EXECUTION")
assert r2["admin_boundary_state"]=="DENIED"
print("PHASE14_TASK_05_ADMIN_BOUNDARY = PASS")