from executive_policy_supersession import evaluate_supersession
assert evaluate_supersession(current_policy_id="p1",replacement_policy_id="p2",replacement_validated=True)["lifecycle_state"]=="SUPERSEDED"
assert evaluate_supersession(current_policy_id="p1",replacement_policy_id=None,replacement_validated=False)["lifecycle_state"]=="ACTIVE"
print("EI_8114_SUPERSESSION_GATE_PASS = True")