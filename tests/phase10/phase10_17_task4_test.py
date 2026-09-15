from src.orchestration.runtime_delivery_reconciliation_lineage import bind_publish_lifecycle_lineage
r=bind_publish_lifecycle_lineage(runtime_request_id="rr1",runtime_result_id="res1",execution_context_id="ec1",qa_gate_record_id="qg1",ceo_approval_record_id="ca1",publisher_gate_record_id="pg1",publish_preparation_id="pp1",publish_authorization_record_id="pa1",publish_execution_record_id="per1",publish_verification_record_id="pvr1",external_resource_id="ext1",publish_idempotency_key="ik1")
assert r["lineage_state"]=="VALID"
print("P1017_TASK_04_LINEAGE = PASS")