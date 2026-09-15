from src.orchestration.runtime_controlled_dispatch_authorization import recheck_dispatch_authorization
r=recheck_dispatch_authorization(authorization_state="AUTHORIZED",expired=False,revoked=False,superseded=False)
assert r["authorization_current"] is True
print("P106_TASK_03_AUTHORIZATION = PASS")