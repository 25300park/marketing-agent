from executive_dashboard_decision_queue import build_pending_decision_queue
r=build_pending_decision_queue([{"decision_id":"d2","readiness":"READY","priority":2},{"decision_id":"d1","readiness":"READY","priority":1}])
assert r[0]["decision_id"]=="d1"
print("P92_TASK_09_DECISION_QUEUE = PASS")