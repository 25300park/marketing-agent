from executive_execution_preparation_dependencies import validate_execution_dependencies
r=validate_execution_dependencies([{"dependency_id":"d2","ready":True},{"dependency_id":"d1","ready":True}])
assert r["dependencies_valid"] is True and r["dependencies"][0]["dependency_id"]=="d1"
print("P911_TASK_10_DEPENDENCIES = PASS")