from src.orchestration.runtime_work_request_lineage import bind_work_request_lineage
r=bind_work_request_lineage(source_command_id="cmd1",source_authorization_id="a1",source_task_mapping_id="tm1")
assert r["lineage_state"]=="VALID"
print("P104_TASK_03_LINEAGE = PASS")