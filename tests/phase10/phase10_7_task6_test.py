from src.orchestration.runtime_execution_context_request import bind_work_request
r=bind_work_request(runtime_request_id="rr1",request_state="READY",immutable=True)
assert r["binding_state"]=="VALID"
print("P107_TASK_06_REQUEST = PASS")