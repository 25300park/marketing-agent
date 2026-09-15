from src.foundations.runtime_command_mapping_read_model import build_task_mapping_read_model
r=build_task_mapping_read_model([{"task_mapping_id":"tm1","mapping_state":"VALID"}])
assert r["mode"]=="READ_ONLY_MAPPING" and r["dispatch_performed"] is False
print("P103_TASK_16_READ_MODEL = PASS")