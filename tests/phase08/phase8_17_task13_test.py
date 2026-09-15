from executive_corrective_action_review_packet import build_executive_review_packet
r=build_executive_review_packet(review_case={"review_id":"r1"},variance_review={},risk_review={},root_causes=[],corrective_actions=[],revisit_recommendation="NO_REVISIT",confidence=.9,evidence_refs=["b","a","a"])
assert r["review_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81713_PACKET_GATE_PASS = True")
