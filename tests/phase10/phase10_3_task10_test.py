from src.orchestration.runtime_command_lineage_mapping import map_command_lineage
r=map_command_lineage(command_id="cmd1",authorization_id="a1",evidence_refs=["e2","e1"])
assert r["lineage_state"]=="VALID" and r["evidence_refs"]==["e1","e2"]
print("P103_TASK_10_LINEAGE = PASS")