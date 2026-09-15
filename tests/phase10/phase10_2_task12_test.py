from src.adapters.runtime_agent_gate_adapter import bind_existing_agent_gates
r=bind_existing_agent_gates(agent_id="AGENT.PUBLISHER",qa_required=True,ceo_approval_required=True,publisher_gate_required=True)
assert r["existing_gates_only"] is True
print("P102_TASK_12_GATE_BINDING = PASS")