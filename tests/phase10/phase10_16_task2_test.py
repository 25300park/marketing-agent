from src.orchestration.runtime_publish_verification_execution_intake import intake_publish_execution
r=intake_publish_execution({"publish_execution_record_id":"per1","execution_state":"EXECUTED","immutable":True,"external_resource_id":"ext1","connector_ref":"conn1"})
assert r["intake_state"]=="VALID"
print("P1016_TASK_02_EXECUTION_INTAKE = PASS")