from src.orchestration.runtime_command_work_type_mapping import map_command_to_work_type
r=map_command_to_work_type("CONTENT_REQUEST")
assert r["work_type"]=="PREPARE_CONTENT" and r["mapping_state"]=="VALID"
print("P103_TASK_04_WORK_TYPE = PASS")