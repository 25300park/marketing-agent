from src.foundations.executive_human_decision_console_read_model import build_human_decision_read_model
r=build_human_decision_read_model({"decisions":[{"decision_id":"d1"}],"summary":{"total_decisions":1}})
assert r["business_state_mutation"] is False and r["execution_authority"]=="NONE"
print("P97_TASK_16_READ_MODEL = PASS")