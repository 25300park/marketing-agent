from src.adapters.executive_corrective_console_phase8_adapter import adapt_phase8_corrective_read_model
src={"case_id":"c1","decision_id":"d1","variance_value":-12,"root_cause":"AUDIENCE_MISMATCH","candidates":[{"candidate_id":"a1"}],"readiness":"READY_FOR_HUMAN_REVIEW","evidence_refs":["e1"]}
r=adapt_phase8_corrective_read_model(src)
assert r["source_phase"]=="PHASE8" and r["auto_corrective_action_performed"] is False and r["decision_reversal_performed"] is False
print("P99_TASK_14_PHASE8_ADAPTER = PASS")