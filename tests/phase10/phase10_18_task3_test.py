from src.orchestration.runtime_operations_request_result import integrate_request_result
r=integrate_request_result(runtime_request_id="rr1",runtime_result_id="res1",request_state="READY",result_state="SUCCEEDED")
assert r["integration_state"]=="VALID"
print("P1018_TASK_03_REQUEST_RESULT = PASS")