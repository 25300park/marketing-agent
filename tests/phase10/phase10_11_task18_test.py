from src.orchestration.runtime_ceo_safety import *
from src.orchestration.runtime_ceo_determinism import *
assert evaluate_ceo_payload_safety({"ceo_approval_record_id":"ca1"})["safety_status"]=="SAFE"
assert evaluate_ceo_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_ceo_authority(["READ_CEO_APPROVAL","AI_CEO_APPROVAL"])["authority_status"]=="BLOCKED"
a={"ceo_approval_record_id":"ca1","decision_evidence_refs":["d2","d1"]}; b={"decision_evidence_refs":["d1","d2"],"ceo_approval_record_id":"ca1"}
assert build_ceo_deterministic_fingerprint(a)==build_ceo_deterministic_fingerprint(b)
print("P1011_TASK_18_SAFETY_DETERMINISM = PASS")