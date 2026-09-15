from src.orchestration.runtime_agent_registry_safety import *
from src.orchestration.runtime_agent_registry_determinism import *
assert evaluate_agent_registry_payload_safety({"agent_id":"AGENT.CONTENT"})["safety_status"]=="SAFE"
assert evaluate_agent_registry_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_agent_registry_authority(["READ_AGENT_REGISTRY","CREATE_AGENT"])["authority_status"]=="BLOCKED"
a={"agent_id":"AGENT.CONTENT","supported_work_types":["PREPARE_CONTENT","ANALYZE_CAMPAIGN"]}
b={"supported_work_types":["ANALYZE_CAMPAIGN","PREPARE_CONTENT"],"agent_id":"AGENT.CONTENT"}
assert build_agent_registry_fingerprint(a)==build_agent_registry_fingerprint(b)
print("P102_TASK_18_SAFETY_DETERMINISM = PASS")