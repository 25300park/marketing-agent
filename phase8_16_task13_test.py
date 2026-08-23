from executive_followup_packet import build_executive_followup_packet
r=build_executive_followup_packet(followup_case={"case_id":"f1"},comparisons=[],risk_summary={},effectiveness="EFFECTIVE",followup_trigger="NONE",confidence=.9,evidence_refs=["b","a","a"])
assert r["review_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81613_PACKET_GATE_PASS = True")