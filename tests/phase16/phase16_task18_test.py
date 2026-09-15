from operations_console_safety import *
from operations_console_accessibility import evaluate_console_accessibility
from operations_console_determinism import *
assert evaluate_console_payload_safety({"role":"QA","section":"QA"})["safety_status"]=="SAFE"
assert evaluate_console_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_console_authority(["READ_CONSOLE","DIRECT_DB_MUTATION"])["authority_status"]=="BLOCKED"
assert evaluate_console_accessibility(status_labels_present=True,keyboard_navigation=True,critical_action_confirmation=True,read_only_state_distinguishable=True,evidence_visible=True)["accessibility_state"]=="PASS"
a={"section":"QA","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"section":"QA"}
assert build_operations_console_deterministic_fingerprint(a)==build_operations_console_deterministic_fingerprint(b)
print("PHASE16_TASK_18_SAFETY_ACCESSIBILITY = PASS")