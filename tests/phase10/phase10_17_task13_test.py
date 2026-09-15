from src.orchestration.runtime_delivery_reconciliation_attention import classify_attention_requirement
r=classify_attention_requirement(verification_state="MISMATCH",lineage_valid=True,residual_mismatch=True,residual_risk="MEDIUM",evidence_complete=True,external_resource_consistent=True)
assert r["attention_required"] is True and r["closure_state"]=="ATTENTION_REQUIRED"
print("P1017_TASK_13_ATTENTION = PASS")