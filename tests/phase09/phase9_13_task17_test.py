from executive_controlled_execution_api import ExecutiveControlledExecutionAPI
from executive_controlled_execution_executor import ControlledExecutorRegistry
reg=ControlledExecutorRegistry(); reg.register("PAUSE_CAMPAIGN", lambda target,parameters,context: {"status":"SUCCEEDED","applied_parameters":parameters})
api=ExecutiveControlledExecutionAPI(registry=reg)
p={"execution_id":"x1","authorization_id":"a1","authorization_state":"AUTHORIZED","authorization_expired":False,"authorization_superseded":False,"authorization_revoked":False,"preparation_id":"p1","preparation_state":"READY","action_type":"PAUSE_CAMPAIGN","prepared_target":{"type":"CAMPAIGN","id":"c1"},"authorized_target":{"type":"CAMPAIGN","id":"c1"},"requested_target":{"type":"CAMPAIGN","id":"c1"},"prepared_parameters":{"mode":"PAUSE"},"authorized_parameters":{"mode":"PAUSE"},"requested_parameters":{"mode":"PAUSE"},"preconditions":[{"precondition_id":"p1","valid":True}],"dependencies":[{"dependency_id":"d1","valid":True}],"evidence_refs":["e1"]}
r=api.execute_authorized(p)
assert r["ok"] is True and r["data"]["execution_state"]=="SUCCEEDED"
print("P913_TASK_17_API = PASS")