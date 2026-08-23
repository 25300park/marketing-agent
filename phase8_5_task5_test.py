from executive_portfolio_conflicts import detect_portfolio_conflict
r=detect_portfolio_conflict(item_a={"item_id":"a","decision_scope":"campaign-x","direction":"UP"},item_b={"item_id":"b","decision_scope":"campaign-x","direction":"DOWN"})
assert r["conflict_level"]=="HIGH"
print("EI_855_CONFLICT_GATE_PASS = True")