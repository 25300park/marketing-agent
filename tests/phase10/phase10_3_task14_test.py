from src.orchestration.runtime_command_mapping_validator import validate_task_mapping
r=validate_task_mapping({"task_mapping_id":"tm1","source_command_id":"cmd1","source_authorization_id":"a1","command_type":"CONTENT_REQUEST","work_type":"PREPARE_CONTENT","target_agent":"AGENT.CONTENT","parameters":{"topic":"x"},"constraints":{"mock_only":True,"no_external_delivery":True},"evidence_refs":["e1"],"priority":50,"depends_on":[]})
assert r["mapping_state"]=="VALID"
print("P103_TASK_14_VALIDATOR = PASS")