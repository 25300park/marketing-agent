from src.orchestration.runtime_retry_authorization import recheck_retry_authorization
r=recheck_retry_authorization(authorization_state="AUTHORIZED",expired=False,revoked=False,superseded=False)
assert r["authorization_current"] is True
print("P109_TASK_09_AUTHORIZATION = PASS")