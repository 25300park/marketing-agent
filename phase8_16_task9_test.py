from executive_risk_materialization_tracking import track_risk_materialization
r=track_risk_materialization([{"risk_id":"r1","materialized":True},{"risk_id":"r2","materialized":False}])
assert r["materialized_count"]==1 and r["risk_state"]=="MATERIALIZED"
print("EI_8169_RISK_MATERIALIZATION_GATE_PASS = True")