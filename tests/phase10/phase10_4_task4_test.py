from src.orchestration.runtime_work_request_identity import build_runtime_request_id
a=build_runtime_request_id(source_authorization_id="a1",source_task_mapping_id="tm1")
b=build_runtime_request_id(source_authorization_id="a1",source_task_mapping_id="tm1")
assert a==b
print("P104_TASK_04_IDENTITY = PASS")