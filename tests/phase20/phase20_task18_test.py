from production_go_live_safety import *
from production_go_live_determinism import *
assert evaluate_go_live_payload_safety({"baseline_id":"base1","state":"READY"})["safety_status"]=="SAFE"
assert evaluate_go_live_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_go_live_authority(["READ_GO_LIVE","AUTO_GO_LIVE"])["authority_status"]=="BLOCKED"
a={"baseline_id":"base1","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"baseline_id":"base1"}
assert build_go_live_deterministic_fingerprint(a)==build_go_live_deterministic_fingerprint(b)
print("PHASE20_TASK_18_SAFETY_DETERMINISM = PASS")