from runtime_agent_work_type_compatibility import validate_agent_work_type_compatibility
assert validate_agent_work_type_compatibility("AGENT.CONTENT","PREPARE_CONTENT")["compatible"] is True
assert validate_agent_work_type_compatibility("AGENT.CONTENT","RUN_QA_REVIEW")["compatible"] is False
print("P102_TASK_06_COMPAT = PASS")