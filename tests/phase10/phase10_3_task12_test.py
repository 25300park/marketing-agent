from src.orchestration.runtime_command_priority_mapping import map_task_priority
assert map_task_priority("NORMAL")["priority"]==50
print("P103_TASK_12_PRIORITY = PASS")