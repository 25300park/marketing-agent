from src.orchestration.runtime_controlled_dispatch_safety import *
from src.orchestration.runtime_controlled_dispatch_determinism import *
assert evaluate_controlled_dispatch_payload_safety({"dispatch_id":"d1","mock_only":True})["safety_status"]=="SAFE"
assert evaluate_controlled_dispatch_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_controlled_dispatch_authority(["CONTROLLED_DISPATCH","PUBLISH_EXTERNAL"])["authority_status"]=="BLOCKED"
a={"dispatch_id":"d1","evidence_refs":["e2","e1"]}; b={"evidence_refs":["e1","e2"],"dispatch_id":"d1"}
assert build_controlled_dispatch_fingerprint(a)==build_controlled_dispatch_fingerprint(b)
print("P106_TASK_18_SAFETY_DETERMINISM = PASS")