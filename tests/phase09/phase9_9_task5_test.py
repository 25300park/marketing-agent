from executive_corrective_console_risk_materialization import build_corrective_risk_materialization_view
r=build_corrective_risk_materialization_view([{"risk_id":"r2","severity":"WARNING"},{"risk_id":"r1","severity":"CRITICAL"}])
assert r[0]["risk_id"]=="r1"
print("P99_TASK_05_RISK_MATERIALIZATION = PASS")