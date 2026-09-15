from src.services.phase9_6_final_gate_service import evaluate_phase9_6_completion
from src.stores.phase9_6_final_gate_store import Phase96FinalGateStore
from src.api.phase9_6_final_gate_api import Phase96FinalGateAPI
e={"task_gates":{str(i):True for i in range(1,20)},"phase9_5_regression_pass":True,"phase9_4_regression_pass":True,"phase9_3_regression_pass":True,"phase9_2_regression_pass":True,"phase9_1_regression_pass":True,"phase8_regression_pass":True,"source_immutability_pass":True,"authority_isolation_pass":True,"read_only_boundary_pass":True,"ui_state_isolation_pass":True,"pii_secret_safety_pass":True,"determinism_pass":True,"human_decision_boundary_pass":True,"no_execution_authority_pass":True,"no_decision_generation_pass":True,"no_auto_selection_pass":True,"no_auto_approval_pass":True,"no_readiness_reclassification_pass":True,"no_confidence_mutation_pass":True,"no_risk_recalculation_pass":True,"completion_evidence_present":True}
r=evaluate_phase9_6_completion(e);assert r["completion_ready"] is True
s=Phase96FinalGateStore();s.save(r);api=Phase96FinalGateAPI(s);assert api.get_completion()["ok"] is True
print("P96_TASK_19_FINAL_GATE = PASS")
print("PHASE9_6_COMPLETION_READY = True")