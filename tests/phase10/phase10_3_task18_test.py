from src.orchestration.runtime_command_mapping_safety import *
from src.orchestration.runtime_command_mapping_determinism import *
assert evaluate_command_mapping_payload_safety({"task_mapping_id":"tm1"})["safety_status"]=="SAFE"
assert evaluate_command_mapping_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_command_mapping_authority(["READ_MAPPING","RUNTIME_DISPATCH"])["authority_status"]=="BLOCKED"
a={"task_mapping_id":"tm1","evidence_refs":["e2","e1"]}; b={"evidence_refs":["e1","e2"],"task_mapping_id":"tm1"}
assert build_command_mapping_fingerprint(a)==build_command_mapping_fingerprint(b)
print("P103_TASK_18_SAFETY_DETERMINISM = PASS")