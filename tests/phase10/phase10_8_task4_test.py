from src.orchestration.runtime_result_agent_output import intake_agent_output
r=intake_agent_output({"type":"text","content":"ok"})
assert r["intake_state"]=="VALID"
print("P108_TASK_04_OUTPUT_INTAKE = PASS")