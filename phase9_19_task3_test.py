from executive_operations_final_control_lineage import validate_phase9_lineage
r=validate_phase9_lineage([
{"phase":"9-11","record_id":"prep1","parent_id":"dec1"},
{"phase":"9-12","record_id":"auth1","parent_id":"prep1"},
{"phase":"9-13","record_id":"exec1","parent_id":"auth1"}])
assert r["lineage_state"]=="VALID"
print("P919_TASK_03_LINEAGE = PASS")