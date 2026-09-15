from executive_decision_governance_packet import build_decision_governance_packet
r=build_decision_governance_packet(decision_record={"decision_id":"d1"},rationale={},rejections=[],accountability={},trace={},evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81513_PACKET_GATE_PASS = True")