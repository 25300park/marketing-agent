from executive_dashboard_corrective_queue import build_corrective_action_queue
r=build_corrective_action_queue([{"review_id":"r1","readiness":"READY"},{"review_id":"r2","readiness":"BLOCKED"}])
assert len(r)==1 and r[0]["review_id"]=="r1"
print("P92_TASK_12_CORRECTIVE_QUEUE = PASS")