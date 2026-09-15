from executive_decision_prep_console_assumptions import build_assumption_view
r=build_assumption_view([{"assumption_id":"a2","state":"VALID"},{"assumption_id":"a1","state":"VALID"}])
assert r[0]["assumption_id"]=="a1"
print("P96_TASK_05_ASSUMPTIONS = PASS")