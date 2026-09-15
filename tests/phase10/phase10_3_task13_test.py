from src.orchestration.runtime_command_dependency_mapping import build_task_dependencies
r=build_task_dependencies(["task1","task2"])
assert r["dependencies"]==["task1","task2"]
print("P103_TASK_13_DEPENDENCIES = PASS")