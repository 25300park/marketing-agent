from executive_review_packet import build_review_packet
r=build_review_packet(decision_record={"decision_id":"d1"},outcome_comparisons=[],followup_state="NONE",confidence=.9,evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_8613_PACKET_GATE_PASS = True")