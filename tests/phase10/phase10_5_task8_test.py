from runtime_dispatch_compatibility import recheck_agent_work_type_compatibility
assert recheck_agent_work_type_compatibility("AGENT.CONTENT","PREPARE_CONTENT")["compatible"] is True
assert recheck_agent_work_type_compatibility("AGENT.CONTENT","RUN_QA_REVIEW")["compatible"] is False
print("P105_TASK_08_COMPATIBILITY = PASS")