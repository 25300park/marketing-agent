from src.orchestration.runtime_dispatch_eligibility_safety import *
from src.orchestration.runtime_dispatch_eligibility_determinism import *
assert evaluate_dispatch_eligibility_payload_safety({"runtime_request_id":"rr1"})["safety_status"]=="SAFE"
assert evaluate_dispatch_eligibility_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_dispatch_eligibility_authority(["READ_ELIGIBILITY","RUNTIME_DISPATCH"])["authority_status"]=="BLOCKED"
a={"runtime_request_id":"rr1","blocking_reasons":["B","A"]}; b={"blocking_reasons":["A","B"],"runtime_request_id":"rr1"}
assert build_dispatch_eligibility_fingerprint(a)==build_dispatch_eligibility_fingerprint(b)
print("P105_TASK_18_SAFETY_DETERMINISM = PASS")