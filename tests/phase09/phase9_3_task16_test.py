from src.foundations.executive_kpi_console_read_model import build_kpi_console_read_model
r=build_kpi_console_read_model({"metrics":[{"metric_id":"m1"}],"summary":{"total_metrics":1}})
assert r["mode"]=="READ_ONLY" and r["business_state_mutation"] is False
print("P93_TASK_16_READ_MODEL = PASS")