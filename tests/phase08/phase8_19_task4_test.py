from executive_corrective_governance_action_binding import bind_selected_corrective_actions
r=bind_selected_corrective_actions(record_id="cr1",selected_action_ids=["ca2","ca1","ca1"])
assert r["selected_action_ids"]==["ca1","ca2"]
print("EI_8194_ACTION_BINDING_GATE_PASS = True")