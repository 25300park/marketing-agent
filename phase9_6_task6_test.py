from executive_decision_prep_console_conflicts import build_decision_conflict_view
r=build_decision_conflict_view([{"conflict_id":"x1","severity":"WARNING"},{"conflict_id":"x2","severity":"CRITICAL"}])
assert r[0]["conflict_id"]=="x2"
print("P96_TASK_06_CONFLICTS = PASS")