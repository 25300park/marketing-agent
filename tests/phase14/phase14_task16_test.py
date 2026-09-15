from production_security_revocation import evaluate_access_revocation
r=evaluate_access_revocation(identity_enabled=False,session_active=True,credential_access_active=True)
assert r["access_state"]=="REVOKED" and r["session_should_terminate"] is True
print("PHASE14_TASK_16_REVOCATION = PASS")