from executive_corrective_decision_console_rejected_candidates import build_rejected_corrective_candidate_view
r=build_rejected_corrective_candidate_view([{"candidate_id":"a2","reason":"cost"},{"candidate_id":"a1","reason":"risk"}])
assert r[0]["candidate_id"]=="a1"
print("P910_TASK_05_REJECTED = PASS")