from executive_execution_preparation_action_binding import bind_corrective_action
r=bind_corrective_action(corrective_decision_id="cd1",candidate_id="a1",action_type="PAUSE_CAMPAIGN")
assert r["candidate_id"]=="a1" and r["execution_authority"]=="NONE"
print("P911_TASK_04_ACTION_BINDING = PASS")