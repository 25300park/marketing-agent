from src.orchestration.runtime_work_request_mapping_intake import intake_valid_task_mapping
r=intake_valid_task_mapping({"task_mapping_id":"tm1","mapping_state":"VALID"})
assert r["intake_state"]=="VALID"
print("P104_TASK_02_MAPPING_INTAKE = PASS")