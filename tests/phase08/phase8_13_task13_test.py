from executive_advisory_packet import build_executive_advisory_packet
r=build_executive_advisory_packet(request={"request_id":"r1"},options=[],tradeoffs=[],lessons=[],confidence=.8,evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81313_PACKET_GATE_PASS = True")