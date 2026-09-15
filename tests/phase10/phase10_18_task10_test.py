from src.orchestration.runtime_operations_publish_execution import integrate_publish_execution
r=integrate_publish_execution(publish_execution_record_id="per1",execution_state="EXECUTED",external_resource_id="ext1")
assert r["execution_state"]=="EXECUTED"
print("P1018_TASK_10_EXECUTION = PASS")