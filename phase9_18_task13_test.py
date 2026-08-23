from executive_recovery_closure_review_packet import build_executive_closure_review_packet
r=build_executive_closure_review_packet(closure_id="cl1",recovery_execution_id="rx1",resolution_class="FULLY_RESOLVED",residual_risk="LOW",evidence_refs=["e1"])
assert r["human_review_required"] is True and r["immutable"] is True
print("P918_TASK_13_REVIEW_PACKET = PASS")