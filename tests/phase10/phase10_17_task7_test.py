from src.orchestration.runtime_delivery_reconciliation_resource_consistency import verify_external_resource_consistency
r=verify_external_resource_consistency(execution_resource_id="ext1",verification_resource_id="ext1",resource_valid=True)
assert r["external_resource_consistent"] is True
print("P1017_TASK_07_RESOURCE = PASS")