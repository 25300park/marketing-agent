from src.orchestration.runtime_dispatch_authorization import recheck_authorization
r=recheck_authorization(authorization_state="AUTHORIZED",expired=False,revoked=False,superseded=False)
assert r["authorization_current"] is True
print("P105_TASK_04_AUTHORIZATION = PASS")