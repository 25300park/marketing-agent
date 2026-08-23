from executive_outcome_console_risk_materialization import build_risk_materialization_view
r=build_risk_materialization_view([{"risk_id":"r2","state":"MATERIALIZED"},{"risk_id":"r1","state":"NOT_MATERIALIZED"}])
assert r[0]["risk_id"]=="r1"
print("P98_TASK_08_RISK_MATERIALIZATION = PASS")