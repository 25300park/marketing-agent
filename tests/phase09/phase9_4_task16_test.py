from src.foundations.executive_advisory_console_read_model import build_advisory_console_read_model
r=build_advisory_console_read_model({"advisories":[{"advisory_id":"a1"}],"summary":{"total_advisories":1}})
assert r["mode"]=="READ_ONLY" and r["business_state_mutation"] is False
print("P94_TASK_16_READ_MODEL = PASS")