from executive_operations_final_control_safety import *
assert evaluate_final_control_authority(["READ_FINAL_CONTROL_PLANE","EXECUTE_ACTION"])["authority_status"]=="BLOCKED"
assert evaluate_final_control_payload_safety({"record_id":"p9final1"})["safety_status"]=="SAFE"
assert evaluate_final_control_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
print("P919_TASK_17_SAFETY = PASS")