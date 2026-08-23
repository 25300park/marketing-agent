from executive_advisory_console_priority import build_priority_view
r=build_priority_view(priority=1,priority_label="HIGH",source_state="PHASE8")
assert r["priority"]==1 and r["mutated"] is False
print("P94_TASK_04_PRIORITY = PASS")