from executive_controlled_execution_idempotency import build_execution_key, ExecutionIdempotencyGuard
k1=build_execution_key(authorization_id="a1",preparation_id="p1",action_type="PAUSE_CAMPAIGN",target_id="c1",parameters={"mode":"PAUSE"})
k2=build_execution_key(authorization_id="a1",preparation_id="p1",action_type="PAUSE_CAMPAIGN",target_id="c1",parameters={"mode":"PAUSE"})
assert k1==k2
g=ExecutionIdempotencyGuard(); assert g.claim(k1,"RUNNING") is True; assert g.claim(k1,"RUNNING") is False
print("P913_TASK_09_IDEMPOTENCY = PASS")