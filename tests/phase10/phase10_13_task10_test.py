from src.orchestration.runtime_publish_preparation_constraints import bind_external_delivery_constraints
r=bind_external_delivery_constraints()
assert r["external_delivery_allowed"] is False and r["publish_execution_allowed"] is False
print("P1013_TASK_10_CONSTRAINTS = PASS")