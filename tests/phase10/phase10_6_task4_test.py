from src.orchestration.runtime_controlled_dispatch_lineage import lock_dispatch_lineage
r=lock_dispatch_lineage(source_command_id="cmd1",source_authorization_id="a1",source_task_mapping_id="tm1",runtime_request_id="rr1",eligibility_decision_id="ed1")
assert r["lineage_locked"] is True
print("P106_TASK_04_LINEAGE = PASS")