from src.adapters.executive_human_decision_console_phase8_adapter import adapt_phase8_human_decision_record
src={"decision_id":"d1","decision_state":"APPROVED","decision_origin":"HUMAN_MANUAL","selected_option_id":"o1","evidence_refs":["e1"]}
r=adapt_phase8_human_decision_record(src)
assert r["source_phase"]=="PHASE8" and r["auto_decision_performed"] is False and r["execution_instruction_created"] is False
print("P97_TASK_14_PHASE8_ADAPTER = PASS")