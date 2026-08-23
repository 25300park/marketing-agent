from executive_decision_packet import build_decision_packet
r=build_decision_packet(portfolio_id="p1",ranked_items=[],summary={},evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_8513_PACKET_GATE_PASS = True")