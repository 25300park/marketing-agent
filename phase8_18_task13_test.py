from executive_corrective_decision_packet import build_human_corrective_decision_packet
r=build_human_corrective_decision_packet(case={"corrective_decision_id":"cd1"},ranked_actions=[],risk_benefit=[],recommendation="HUMAN_REVIEW_REQUIRED",confidence=.9,evidence_refs=["b","a","a"])
assert r["approval_authority"]=="HUMAN_ONLY" and r["execution_authority"]=="NONE" and r["evidence_refs"]==["a","b"]
print("EI_81813_PACKET_GATE_PASS = True")