from executive_controlled_recovery_idempotency import build_recovery_execution_key, RecoveryIdempotencyGuard
k1=build_recovery_execution_key(authorization_id="ra1",preparation_id="rp1",recovery_type="RETRY",target_id="s1",parameters={"step":"failed_only"})
k2=build_recovery_execution_key(authorization_id="ra1",preparation_id="rp1",recovery_type="RETRY",target_id="s1",parameters={"step":"failed_only"})
assert k1==k2
g=RecoveryIdempotencyGuard(); assert g.claim(k1,"RUNNING") is True; assert g.claim(k1,"RUNNING") is False
print("P917_TASK_09_IDEMPOTENCY = PASS")