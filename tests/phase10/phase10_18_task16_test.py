from src.orchestration.runtime_operations_attention import build_runtime_attention_view
r=build_runtime_attention_view(qa_state="PASS",ceo_state="APPROVED",publisher_state="PUBLISH_READY",retry_manual_review_required=False,preparation_state="PREPARED",authorization_state="AUTHORIZED",execution_state="EXECUTED",verification_state="VERIFIED",closure_state="CLOSED",lineage_valid=True,evidence_complete=True,state_consistent=True)
assert r["attention_required"] is False
r2=build_runtime_attention_view(qa_state="PASS",ceo_state="APPROVED",publisher_state="BLOCKED",retry_manual_review_required=False,preparation_state="PREPARED",authorization_state="AUTHORIZED",execution_state="EXECUTED",verification_state="VERIFIED",closure_state="CLOSED",lineage_valid=True,evidence_complete=True,state_consistent=True)
assert r2["attention_required"] is True
print("P1018_TASK_16_ATTENTION = PASS")