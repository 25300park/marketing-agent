from src.orchestration.runtime_operations_state_consistency import evaluate_runtime_state_consistency
r=evaluate_runtime_state_consistency(qa_state="PASS",ceo_state="APPROVED",publisher_state="PUBLISH_READY",authorization_state="AUTHORIZED",execution_state="EXECUTED",verification_state="VERIFIED",closure_state="CLOSED")
assert r["state_consistency"]=="CONSISTENT"
r2=evaluate_runtime_state_consistency(qa_state="FAIL",ceo_state="APPROVED",publisher_state="PUBLISH_READY",authorization_state="AUTHORIZED",execution_state="EXECUTED",verification_state="VERIFIED",closure_state="CLOSED")
assert r2["state_consistency"]=="ATTENTION_REQUIRED"
print("P1018_TASK_14_STATE_CONSISTENCY = PASS")