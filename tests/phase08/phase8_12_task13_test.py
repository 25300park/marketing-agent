from executive_decision_support_packet import build_decision_support_packet
r=build_decision_support_packet(query={"query":"roas"},ranked_cases=[],applicability_summary={},confidence=.9,evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81213_PACKET_GATE_PASS = True")