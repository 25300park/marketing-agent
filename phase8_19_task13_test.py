from executive_corrective_governance_packet import build_governance_closure_packet
r=build_governance_closure_packet(record={"record_id":"cr1"},rationale={},selected_actions=[],rejected_actions=[],accountability={},trace={},closure_state="CLOSURE_READY",evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81913_PACKET_GATE_PASS = True")