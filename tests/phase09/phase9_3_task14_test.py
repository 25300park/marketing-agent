from src.adapters.executive_kpi_console_phase8_adapter import adapt_phase8_kpi_read_model
src={"metric_id":"m1","name":"ROAS","current_value":3.1,"previous_value":2.8,"trend":"UP","health":"HEALTHY","freshness":"FRESH","confidence":.91,"evidence_refs":["e1"]}
r=adapt_phase8_kpi_read_model(src)
assert r["source_phase"]=="PHASE8" and r["health"]=="HEALTHY" and r["metric_recalculation_performed"] is False
print("P93_TASK_14_PHASE8_ADAPTER = PASS")