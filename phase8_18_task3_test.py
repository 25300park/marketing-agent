from executive_corrective_decision_review_binding import bind_review_packet
r=bind_review_packet(corrective_decision_id="cd1",review_id="r1",review_packet_ref="rp1",corrective_action_ids=["ca2","ca1"])
assert r["corrective_action_ids"]==["ca1","ca2"]
print("EI_8183_REVIEW_BINDING_GATE_PASS = True")