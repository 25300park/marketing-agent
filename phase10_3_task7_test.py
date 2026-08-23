from runtime_command_agent_compatibility import validate_mapping_compatibility
assert validate_mapping_compatibility("AGENT.CONTENT","PREPARE_CONTENT")["compatible"] is True
print("P103_TASK_07_COMPATIBILITY = PASS")