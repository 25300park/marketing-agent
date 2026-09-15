from src.adapters.live_connector_safety import *
from src.adapters.live_connector_determinism import *
assert evaluate_live_connector_payload_safety({"connector":"WORDPRESS","credential_ref":"cred1"})["safety_status"]=="SAFE"
assert evaluate_live_connector_payload_safety({"access_token":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_live_connector_authority(["READ_CONNECTOR","AUTO_LIVE_ENABLEMENT"])["authority_status"]=="BLOCKED"
a={"connector":"WORDPRESS","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"connector":"WORDPRESS"}
assert build_live_connector_deterministic_fingerprint(a)==build_live_connector_deterministic_fingerprint(b)
print("PHASE12_TASK_18_SAFETY_DETERMINISM = PASS")