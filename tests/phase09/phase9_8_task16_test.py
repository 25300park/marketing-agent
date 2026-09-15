from src.foundations.executive_outcome_console_read_model import build_outcome_console_read_model
r=build_outcome_console_read_model({"cases":[{"case_id":"o1"}],"summary":{"total_cases":1}})
assert r["mode"]=="READ_ONLY" and r["decision_record_mutation"] is False and r["execution_authority"]=="NONE"
print("P98_TASK_16_READ_MODEL = PASS")