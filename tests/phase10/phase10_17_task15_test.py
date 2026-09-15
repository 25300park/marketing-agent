from src.orchestration.runtime_delivery_closure_record import build_delivery_closure_record
r=build_delivery_closure_record(delivery_closure_record_id="dc1",delivery_reconciliation_record_id="dr1",runtime_result_id="res1",publish_execution_record_id="per1",publish_verification_record_id="pvr1",external_resource_id="ext1",closure_state="CLOSED",closure_reason="verified",attention_required=False,blocking_findings=[],evidence_refs=["e1"],closed_at="t1")
assert r["immutable"] is True
print("P1017_TASK_15_CLOSURE_RECORD = PASS")