from operations_console_security import build_security_access_console
r=build_security_access_console(roles=["CEO","QA","PUBLISHER"],authorization_failures=1,revoked_identities=0,privilege_escalation_events=0,rate_limit_blocks=0)
assert r["console_state"]=="READY" and r["role_self_elevation_allowed"] is False
print("PHASE16_TASK_14_SECURITY = PASS")