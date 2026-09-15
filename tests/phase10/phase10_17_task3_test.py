from src.orchestration.runtime_delivery_reconciliation_eligibility import evaluate_reconciliation_eligibility
r=evaluate_reconciliation_eligibility(verification_state="VERIFIED",verification_record_immutable=True,external_resource_id="ext1")
assert r["reconciliation_state"]=="READY"
r2=evaluate_reconciliation_eligibility(verification_state="MISMATCH",verification_record_immutable=True,external_resource_id="ext1")
assert r2["reconciliation_state"]=="ATTENTION_REQUIRED"
print("P1017_TASK_03_ELIGIBILITY = PASS")