from src.adapters.executive_decision_prep_console_phase8_adapter import adapt_phase8_decision_preparation
src={"decision_id":"d1","question":"Q","confidence":.9,"risk_state":"WATCH","readiness":"READY_FOR_HUMAN_DECISION","evidence_state":"SUFFICIENT","alternatives":[{"option_id":"o1"}]}
r=adapt_phase8_decision_preparation(src)
assert r["source_phase"]=="PHASE8" and r["decision_generation_performed"] is False and r["readiness_reclassification_performed"] is False
print("P96_TASK_14_PHASE8_ADAPTER = PASS")