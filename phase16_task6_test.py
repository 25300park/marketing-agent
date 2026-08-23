from operations_console_qa import build_qa_queue_console
r=build_qa_queue_console([{"item_id":"q1","state":"PENDING"}],role="QA")
assert r["console_state"]=="READY" and r["authority_scope"]=="QA_ONLY"
print("PHASE16_TASK_06_QA = PASS")