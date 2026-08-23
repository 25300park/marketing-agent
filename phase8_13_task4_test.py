from executive_consensus_detection import detect_consensus
r=detect_consensus([{"direction":"UP"},{"direction":"UP"},{"direction":"DOWN"}])
assert r["consensus_state"]=="SUPPORTED" and r["dominant_direction"]=="UP"
print("EI_8134_CONSENSUS_GATE_PASS = True")