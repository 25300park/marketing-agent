from executive_portfolio_sequence import sequence_items
r=sequence_items([{"item_id":"b"},{"item_id":"a"}],{"b":["a"],"a":[]})
assert [x["item_id"] for x in r]==["a","b"]
print("EI_857_SEQUENCE_GATE_PASS = True")