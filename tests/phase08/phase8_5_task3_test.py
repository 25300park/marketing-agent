from executive_portfolio_aggregation import aggregate_portfolio
r=aggregate_portfolio([{"item_id":"a","priority":"CRITICAL","risk_level":"HIGH"}])
assert r["summary"]["total_items"]==1 and r["summary"]["critical_items"]==1
print("EI_853_AGGREGATION_GATE_PASS = True")