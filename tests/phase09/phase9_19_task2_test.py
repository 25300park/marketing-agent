from src.ops.executive_operations_final_control_phase_inventory import build_phase9_inventory
r=build_phase9_inventory({str(i):True for i in range(1,19)})
assert r["complete"] is True and r["phase_count"]==18
print("P919_TASK_02_PHASE_INVENTORY = PASS")