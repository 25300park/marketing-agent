from src.foundations.runtime_gate_binding_contracts import build_runtime_gate_binding
r=build_runtime_gate_binding(work_type="PREPARE_PUBLISHER_PAYLOAD",qa_required=True,ceo_approval_required=True,publisher_gate_required=True)
assert r["qa_required"] and r["ceo_approval_required"] and r["publisher_gate_required"]
print("P101_TASK_15_GATE_BINDING = PASS")