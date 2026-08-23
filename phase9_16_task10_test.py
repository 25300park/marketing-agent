from executive_recovery_preparation_dependencies import validate_recovery_dependencies
r=validate_recovery_dependencies([{"dependency_id":"d2","valid":True},{"dependency_id":"d1","valid":True}])
assert r["dependencies_valid"] is True and r["dependencies"][0]["dependency_id"]=="d1"
print("P916_TASK_10_DEPENDENCIES = PASS")