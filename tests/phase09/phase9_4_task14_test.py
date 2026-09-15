from src.adapters.executive_advisory_console_phase8_adapter import adapt_phase8_advisory_read_model
src={"advisory_id":"a1","recommendation":"Test more creatives","priority":1,"confidence":.9,"risk_state":"WATCH","readiness":"READY","evidence_refs":["e1"]}
r=adapt_phase8_advisory_read_model(src)
assert r["source_phase"]=="PHASE8" and r["recommendation_recalculation_performed"] is False
print("P94_TASK_14_PHASE8_ADAPTER = PASS")