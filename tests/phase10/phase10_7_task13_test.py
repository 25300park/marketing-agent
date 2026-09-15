from src.orchestration.runtime_execution_context_gates import bind_execution_gates
r=bind_execution_gates(qa_required=True,ceo_approval_required=True,publisher_gate_required=False)
assert r["gate_mutation_allowed"] is False
print("P107_TASK_13_GATES = PASS")