from src.orchestration.runtime_command_gate_mapping import map_gate_requirements
r=map_gate_requirements(work_type="PREPARE_PUBLISHER_PAYLOAD")
assert r["qa_required"] and r["ceo_approval_required"] and r["publisher_gate_required"]
print("P103_TASK_11_GATES = PASS")