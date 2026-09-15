from src.foundations.runtime_lineage_contracts import validate_runtime_lineage
r=validate_runtime_lineage(source_decision_id="d1",source_authorization_id="a1",authorization_state="AUTHORIZED")
assert r["lineage_state"]=="VALID"
print("P101_TASK_04_LINEAGE = PASS")