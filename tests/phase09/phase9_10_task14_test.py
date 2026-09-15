from src.adapters.executive_corrective_decision_console_phase8_adapter import adapt_phase8_corrective_governance_record
src={"corrective_decision_id":"cd1","original_decision_id":"d1","decision_state":"APPROVED","decision_origin":"HUMAN_MANUAL","selected_candidate_id":"a1","evidence_refs":["e1"]}
r=adapt_phase8_corrective_governance_record(src)
assert r["source_phase"]=="PHASE8" and r["auto_corrective_decision_performed"] is False and r["execution_instruction_created"] is False
print("P910_TASK_14_PHASE8_ADAPTER = PASS")