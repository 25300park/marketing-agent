from executive_portfolio_priority import prioritize_portfolio
r=prioritize_portfolio([{"item_id":"a","impact_score":2,"alignment_score":1,"confidence":.9,"risk_level":"LOW"},{"item_id":"b","impact_score":2,"alignment_score":1,"confidence":.9,"risk_level":"HIGH"}])
assert r[0]["item_id"]=="a" and r[0]["rank"]==1
print("EI_8511_PRIORITY_GATE_PASS = True")