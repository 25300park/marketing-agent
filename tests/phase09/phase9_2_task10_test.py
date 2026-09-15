from executive_dashboard_advisory_queue import build_advisory_priority_queue
r=build_advisory_priority_queue([{"advisory_id":"a1","priority":3,"confidence":.8},{"advisory_id":"a2","priority":1,"confidence":.9}])
assert r[0]["advisory_id"]=="a2"
print("P92_TASK_10_ADVISORY_QUEUE = PASS")