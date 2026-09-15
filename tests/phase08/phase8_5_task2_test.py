from executive_portfolio_item import normalize_portfolio_item
r=normalize_portfolio_item({"item_id":"i1","source_type":"scenario","evidence_refs":["b","a","a"]})
assert r["source_type"]=="SCENARIO" and r["evidence_refs"]==["a","b"]
print("EI_852_ITEM_GATE_PASS = True")