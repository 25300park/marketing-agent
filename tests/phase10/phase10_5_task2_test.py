from src.orchestration.runtime_dispatch_request_intake import intake_runtime_request
r=intake_runtime_request({"runtime_request_id":"rr1","request_state":"READY","immutable":True})
assert r["intake_state"]=="VALID"
print("P105_TASK_02_REQUEST_INTAKE = PASS")