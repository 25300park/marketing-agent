from executive_decision_safety import *
assert evaluate_decision_safety({"recommendation_id":"r1"})["safety_status"]=="SAFE"
assert evaluate_decision_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_decision_authority(["READ_EXECUTIVE_DECISION","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
print("EI_8316_SAFETY_GATE_PASS = True")