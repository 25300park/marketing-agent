from executive_execution_authorization_accountability import build_execution_authorization_accountability
r=build_execution_authorization_accountability(authorization_id="auth1",authorized_by_role="CEO",accountability_owner="CMO",valid_until="2026-09-01T00:00:00+08:00")
assert r["accountability_state"]=="ACTIVE" and r["execution_performed"] is False
print("P912_TASK_15_ACCOUNTABILITY = PASS")