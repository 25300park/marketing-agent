from executive_policy_change_packet import build_policy_change_packet
r=build_policy_change_packet(proposal={"proposal_id":"p1"},validation={},impact={},conflicts={},adoption_plan={},rollback_plan={},confidence=.9,evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_mode"]=="MANUAL_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_8813_PACKET_GATE_PASS = True")