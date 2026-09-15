from src.gates.executive_policy_closure_readiness import evaluate_closure_readiness
assert evaluate_closure_readiness(evidence_state="VALID",effectiveness="EFFECTIVE",rollback_state="NOT_REQUIRED",authority_status="VALID")=="READY_TO_CLOSE"
assert evaluate_closure_readiness(evidence_state="BROKEN",effectiveness="EFFECTIVE",rollback_state="NOT_REQUIRED",authority_status="VALID")=="BLOCKED"
print("EI_8107_CLOSURE_GATE_PASS = True")