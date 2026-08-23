from executive_execution_authorization_dependencies import confirm_authorization_dependencies
r=confirm_authorization_dependencies([{"dependency_id":"d2","confirmed":True},{"dependency_id":"d1","confirmed":True}])
assert r["dependencies_confirmed"] is True and r["dependencies"][0]["dependency_id"]=="d1"
print("P912_TASK_08_DEPENDENCIES = PASS")