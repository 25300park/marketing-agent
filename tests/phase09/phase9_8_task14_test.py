from src.adapters.executive_outcome_console_phase8_adapter import adapt_phase8_outcome_read_model
src={"case_id":"o1","decision_id":"d1","expected_value":20,"actual_value":8,"variance_value":-12,"effectiveness":"PARTIAL","followup_trigger":"REVIEW_REQUIRED","followup_readiness":"READY","evidence_refs":["e1"]}
r=adapt_phase8_outcome_read_model(src)
assert r["source_phase"]=="PHASE8" and r["outcome_fabrication_performed"] is False and r["expected_outcome_mutation_performed"] is False
print("P98_TASK_14_PHASE8_ADAPTER = PASS")