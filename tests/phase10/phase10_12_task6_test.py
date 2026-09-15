from src.orchestration.runtime_publisher_existing_structure import resolve_existing_publisher_structure
r=resolve_existing_publisher_structure(agent_id="AGENT.PUBLISHER",service_ref="publisher_gate_service",existing_structure=True)
assert r["resolved"] is True and r["new_publisher_system_created"] is False
print("P1012_TASK_06_EXISTING_STRUCTURE = PASS")