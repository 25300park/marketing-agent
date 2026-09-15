from executive_manual_rollout_packet import build_manual_rollout_packet
r=build_manual_rollout_packet(candidate={},precheck={},window={},owner={},rollback_readiness="READY",validation_plan={},evidence_refs=["b","a","a"])
assert r["decision_authority"]=="HUMAN_ONLY" and r["execution_mode"]=="MANUAL_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_8910_PACKET_GATE_PASS = True")