from executive_portfolio_alignment import score_alignment
r=score_alignment(objective_weights={"growth":1,"efficiency":1},item_contributions={"growth":1,"efficiency":.5})
assert r["alignment_score"]==.75 and r["status"]=="ALIGNED"
print("EI_8510_ALIGNMENT_GATE_PASS = True")