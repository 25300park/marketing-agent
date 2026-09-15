from src.foundations.executive_corrective_decision_console_read_model import build_corrective_decision_read_model
r=build_corrective_decision_read_model({"decisions":[{"corrective_decision_id":"cd1"}],"summary":{"total_decisions":1}})
assert r["execution_authority"]=="NONE" and r["original_decision_mutation"] is False and r["outcome_record_mutation"] is False
print("P910_TASK_16_READ_MODEL = PASS")