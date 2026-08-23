from executive_contradiction_resolution import evaluate_contradiction
r=evaluate_contradiction([{"direction":"UP"},{"direction":"DOWN"}])
assert r["synthesis_state"]=="CONFLICTED"
r2=evaluate_contradiction([{"direction":"UP"}])
assert r2["synthesis_state"]=="SUPPORTED"
print("EI_8135_CONTRADICTION_GATE_PASS = True")