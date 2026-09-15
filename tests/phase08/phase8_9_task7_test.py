from src.gates.executive_adoption_rollback_readiness import evaluate_rollback_readiness
assert evaluate_rollback_readiness(rollback_state="DEFINED",owner_assigned=True,trigger_count=1)=="READY"
assert evaluate_rollback_readiness(rollback_state="INCOMPLETE",owner_assigned=True,trigger_count=1)=="BLOCKED"
print("EI_897_ROLLBACK_READINESS_GATE_PASS = True")