from executive_corrective_governance_closure import evaluate_corrective_closure_readiness
assert evaluate_corrective_closure_readiness(decision_state="APPROVED",authority_state="VALID",consistency_state="VALID",lineage_status="VALID",evidence_state="VALIDATED")=="CLOSURE_READY"
assert evaluate_corrective_closure_readiness(decision_state="APPROVED",authority_state="BLOCKED",consistency_state="VALID",lineage_status="VALID",evidence_state="VALIDATED")=="BLOCKED"
print("EI_81912_CLOSURE_READINESS_GATE_PASS = True")