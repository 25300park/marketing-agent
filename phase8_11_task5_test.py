from executive_policy_retirement import evaluate_retirement
assert evaluate_retirement(lifecycle_state="SUPERSEDED",closure_state="READY_TO_CLOSE",unresolved_followups=False)=="RETIRED"
assert evaluate_retirement(lifecycle_state="SUPERSEDED",closure_state="READY_TO_CLOSE",unresolved_followups=True)=="BLOCKED"
print("EI_8115_RETIREMENT_GATE_PASS = True")