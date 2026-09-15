from executive_policy_closure_packet import build_policy_closure_packet
r=build_policy_closure_packet(adoption_record={},effectiveness="EFFECTIVE",closure_state="READY_TO_CLOSE",rollback_outcome={"rollback_state":"NOT_REQUIRED"},followup_state="NONE",evidence_refs=["b","a","a"])
assert r["closure_authority"]=="HUMAN_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_81013_PACKET_GATE_PASS = True")