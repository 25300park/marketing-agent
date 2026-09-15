from src.api.runtime_command_mapping_api import RuntimeCommandMappingAPI
api=RuntimeCommandMappingAPI([{"task_mapping_id":"tm1","source_command_id":"cmd1"}])
assert api.get_mapping("tm1")["ok"] is True
assert api.get_by_command("cmd1")["ok"] is True
assert not hasattr(api,"dispatch")
print("P103_TASK_17_API = PASS")