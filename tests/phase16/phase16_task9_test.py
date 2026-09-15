from src.orchestration.operations_console_runtime import build_runtime_operations_console
r=build_runtime_operations_console({"runtime_request_id":"r1","dispatch_record_id":"d1","execution_context_id":"e1","runtime_result_id":"rr1","qa_state":"PASS","ceo_state":"APPROVED","publisher_state":"PUBLISH_READY","publish_state":"VERIFIED","closure_state":"CLOSED"})
assert r["console_state"]=="READY" and r["lineage_visible"] is True
print("PHASE16_TASK_09_RUNTIME = PASS")