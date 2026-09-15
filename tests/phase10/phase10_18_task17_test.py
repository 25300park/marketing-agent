from src.orchestration.runtime_operations_stage import resolve_runtime_operations_stage
from src.foundations.runtime_operations_read_model import build_runtime_operations_read_model
from src.api.runtime_operations_api import RuntimeOperationsAPI
stage=resolve_runtime_operations_stage(closure_state="CLOSED",verification_state="VERIFIED",execution_state="EXECUTED",authorization_state="AUTHORIZED",preparation_state="PREPARED",publisher_state="PUBLISH_READY",ceo_state="APPROVED",qa_state="PASS",result_state="SUCCEEDED",dispatch_state="DISPATCHED")
assert stage["current_stage"]=="CLOSED"
row=build_runtime_operations_read_model(runtime_operations_id="ro1",runtime_request_id="rr1",runtime_result_id="res1",current_operational_state="CLOSED",current_stage="CLOSED",agent_id="AGENT.CONTENT",work_type="PREPARE_CONTENT",qa_state="PASS",ceo_state="APPROVED",publisher_state="PUBLISH_READY",publish_preparation_state="PREPARED",publish_authorization_state="AUTHORIZED",publish_execution_state="EXECUTED",publish_verification_state="VERIFIED",delivery_closure_state="CLOSED",attention_required=False,attention_reasons=[],lineage_valid=True,state_consistent=True,evidence_complete=True,external_resource_id="ext1",updated_at="t1")
assert row["read_only"] is True
api=RuntimeOperationsAPI([row])
assert api.get_operation("ro1")["ok"] is True and api.get_by_request("rr1")["ok"] is True and api.get_closed()["ok"] is True
assert not hasattr(api,"execute") and not hasattr(api,"approve") and not hasattr(api,"publish")
print("P1018_TASK_17_READ_MODEL_API = PASS")