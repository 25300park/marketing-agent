from src.orchestration.runtime_publish_execution_classification import classify_publish_execution_state
assert classify_publish_execution_state(preconditions_valid=True,connector_invoked=True,accepted=True,external_resource_id="ext1")["execution_state"]=="EXECUTED"
assert classify_publish_execution_state(preconditions_valid=True,connector_invoked=True,accepted=False,external_resource_id=None)["execution_state"]=="FAILED"
assert classify_publish_execution_state(preconditions_valid=False,connector_invoked=False,accepted=False,external_resource_id=None)["execution_state"]=="BLOCKED"
print("P1015_TASK_15_CLASSIFICATION = PASS")