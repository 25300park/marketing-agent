from src.orchestration.runtime_qa_safety import *
from src.orchestration.runtime_qa_determinism import *
assert evaluate_qa_payload_safety({"qa_gate_record_id":"qg1"})["safety_status"]=="SAFE"
assert evaluate_qa_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_qa_authority(["READ_QA_GATE","QA_PASS_OVERRIDE"])["authority_status"]=="BLOCKED"
a={"qa_gate_record_id":"qg1","blocking_findings":["B","A"]}; b={"blocking_findings":["A","B"],"qa_gate_record_id":"qg1"}
assert build_qa_deterministic_fingerprint(a)==build_qa_deterministic_fingerprint(b)
print("P1010_TASK_18_SAFETY_DETERMINISM = PASS")