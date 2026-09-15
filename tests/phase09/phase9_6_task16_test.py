from src.foundations.executive_decision_prep_console_read_model import build_decision_preparation_read_model
r=build_decision_preparation_read_model({"decisions":[{"decision_id":"d1"}],"summary":{"total_decisions":1}})
assert r["mode"]=="READ_ONLY" and r["business_state_mutation"] is False
print("P96_TASK_16_READ_MODEL = PASS")