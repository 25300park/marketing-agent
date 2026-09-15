from src.orchestration.runtime_controlled_dispatch_context import build_execution_context
r=build_execution_context(source_command_id="cmd1",source_authorization_id="a1",source_task_mapping_id="tm1",runtime_request_id="rr1",eligibility_decision_id="ed1")
assert r["immutable"] is True
print("P106_TASK_10_CONTEXT = PASS")