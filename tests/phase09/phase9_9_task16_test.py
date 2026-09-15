from src.foundations.executive_corrective_console_read_model import build_corrective_console_read_model
r=build_corrective_console_read_model({"cases":[{"case_id":"c1"}],"summary":{"total_cases":1}})
assert r["mode"]=="READ_ONLY" and r["execution_authority"]=="NONE" and r["decision_record_mutation"] is False
print("P99_TASK_16_READ_MODEL = PASS")