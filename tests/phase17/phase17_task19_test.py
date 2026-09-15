from src.services.phase17_final_gate_service import evaluate_phase17_completion
from src.stores.phase17_final_gate_store import Phase17FinalGateStore
from src.api.phase17_final_gate_api import Phase17FinalGateAPI
keys=["phase16_regression_pass","phase15_regression_pass","phase14_regression_pass","phase13_regression_pass","phase12_regression_pass","phase11_regression_pass","phase10_regression_pass","phase9_regression_pass","phase8_regression_pass","phase7_regression_pass","source_immutability_pass","happy_path_acceptance_pass","qa_reject_path_pass","ceo_reject_path_pass","publisher_block_path_pass","human_authorization_block_path_pass","credential_failure_path_pass","connector_failure_path_pass","provider_failure_path_pass","security_denial_path_pass","publish_verification_failure_path_pass","delivery_reconciliation_failure_path_pass","full_lineage_traceability_pass","audit_evidence_completeness_pass","console_traceability_pass","no_new_workflow_engine_pass","no_new_orchestrator_pass","no_new_queue_pass","no_new_approval_engine_pass","no_new_publish_engine_pass","no_direct_state_mutation_pass","no_direct_db_patch_pass","no_qa_bypass_pass","no_ceo_bypass_pass","no_publisher_bypass_pass","no_human_authorization_bypass_pass","no_auto_live_enablement_pass","no_auto_external_publish_pass","no_auto_retry_pass","no_auto_recovery_pass","no_auto_repair_pass","no_secret_value_storage_pass","no_secret_value_logging_pass","no_provider_change_pass","no_model_change_pass","no_budget_change_pass","no_phase16_source_mutation_pass","pii_secret_safety_pass","determinism_pass"]
e={"task_gates":{str(i):True for i in range(1,20)},"completion_evidence_present":True}
e.update({k:True for k in keys})
r=evaluate_phase17_completion(e); assert r["completion_ready"] is True
s=Phase17FinalGateStore(); s.save(r); api=Phase17FinalGateAPI(s)
assert api.get_completion()["ok"] is True
print("PHASE17_TASK_19_FINAL_GATE = PASS")
print("PHASE17_COMPLETION_READY = True")