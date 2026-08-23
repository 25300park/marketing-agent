from executive_kpi_console_safety import *
from executive_kpi_console_determinism import *
assert evaluate_kpi_console_payload_safety({"metric_id":"m1"})["safety_status"]=="SAFE"
assert evaluate_kpi_console_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_kpi_console_authority(["VIEW_KPI","CHANGE_THRESHOLD"])["authority_status"]=="BLOCKED"
a={"metric_ids":["m2","m1"],"x":1};b={"x":1,"metric_ids":["m1","m2"]}
assert build_kpi_console_fingerprint(a)==build_kpi_console_fingerprint(b)
print("P93_TASK_18_SAFETY_DETERMINISM = PASS")