from src.orchestration.runtime_execution_context_mapping import bind_task_mapping
r=bind_task_mapping(source_task_mapping_id="tm1",mapping_state="VALID")
assert r["binding_state"]=="VALID"
print("P107_TASK_05_MAPPING = PASS")