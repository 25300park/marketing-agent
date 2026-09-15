from src.orchestration.runtime_publisher_classification import classify_publisher_state
assert classify_publisher_state(validation_passed=True,blocking_findings=[],dependencies_valid=True,payload_valid=True)["publisher_state"]=="PUBLISH_READY"
assert classify_publisher_state(validation_passed=True,blocking_findings=["x"],dependencies_valid=True,payload_valid=True)["publisher_state"]=="BLOCKED"
print("P1012_TASK_13_CLASSIFICATION = PASS")