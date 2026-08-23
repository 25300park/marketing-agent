from executive_advisory_console_conflicts import build_contradiction_view
r=build_contradiction_view([{"conflict_id":"x1","severity":"WARNING"},{"conflict_id":"x2","severity":"CRITICAL"}])
assert r[0]["conflict_id"]=="x2"
print("P94_TASK_11_CONFLICTS = PASS")