from src.orchestration.runtime_command_parameter_mapping import map_command_parameters
r=map_command_parameters({"topic":"BGC rentals"})
assert r["mapping_state"]=="VALID"
print("P103_TASK_08_PARAMETERS = PASS")