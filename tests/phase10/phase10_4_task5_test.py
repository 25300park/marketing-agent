from src.orchestration.runtime_work_request_work_type import bind_work_type
assert bind_work_type("PREPARE_CONTENT")["binding_state"]=="VALID"
print("P104_TASK_05_WORK_TYPE = PASS")