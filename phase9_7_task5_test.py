from executive_human_decision_console_rejected_options import build_rejected_option_view
r=build_rejected_option_view([{"option_id":"o2","reason":"risk"},{"option_id":"o1","reason":"cost"}])
assert r[0]["option_id"]=="o1"
print("P97_TASK_05_REJECTED_OPTIONS = PASS")