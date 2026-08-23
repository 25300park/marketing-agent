from executive_risk_materialization_review import review_risk_materialization
r=review_risk_materialization([{"risk_id":"x","materialized":True},{"risk_id":"y","materialized":False}])
assert r["materialized_count"]==1 and r["risk_review_state"]=="REVIEW_REQUIRED"
print("EI_8175_RISK_REVIEW_GATE_PASS = True")