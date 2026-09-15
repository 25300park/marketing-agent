from executive_controlled_recovery_api import ExecutiveControlledRecoveryAPI
from executive_controlled_recovery_executor import ControlledRecoveryExecutorRegistry
reg=ControlledRecoveryExecutorRegistry()
reg.register("RETRY", lambda target,parameters,context: {"status":"SUCCEEDED","applied_parameters":parameters,"observed_outcome":{"state":"SUCCEEDED"}})
api=ExecutiveControlledRecoveryAPI(registry=reg)
p={"recovery_execution_id":"rx1","authorization_id":"ra1","authorization_state":"AUTHORIZED","authorization_expired":False,"authorization_superseded":False,"authorization_revoked":False,"preparation_id":"rp1","preparation_state":"READY","preparation_stale":False,"preparation_superseded":False,"recovery_type":"RETRY","authorized_target":{"type":"SCHEDULE","id":"s1"},"prepared_target":{"type":"SCHEDULE","id":"s1"},"requested_target":{"type":"SCHEDULE","id":"s1"},"authorized_parameters":{"step":"failed_only"},"prepared_parameters":{"step":"failed_only"},"requested_parameters":{"step":"failed_only"},"preconditions":[{"precondition_id":"p1","valid":True}],"dependencies":[],"expected_recovery_outcome":{"state":"SUCCEEDED"},"evidence_refs":["e1"],"case_id":"rc1","original_execution_id":"x1"}
r=api.execute_authorized_recovery(p)
assert r["ok"] is True and r["data"]["recovery_state"]=="SUCCEEDED" and r["data"]["verification_state"]=="RECOVERY_VERIFIED"
print("P917_TASK_17_API = PASS")