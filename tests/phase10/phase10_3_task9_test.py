from src.orchestration.runtime_command_constraint_mapping import map_command_constraints
r=map_command_constraints({"mock_only":True,"no_external_delivery":True})
assert r["mapping_state"]=="VALID"
print("P103_TASK_09_CONSTRAINTS = PASS")