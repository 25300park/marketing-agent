from executive_human_decision_packet import build_human_decision_packet
r=build_human_decision_packet(validation_request={"validation_id":"v1"},alternatives=[],risk_summary={},dependencies={},confidence=.8,evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81413_PACKET_GATE_PASS = True")