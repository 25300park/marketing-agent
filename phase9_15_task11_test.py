from executive_recovery_governance_tradeoff import build_recovery_tradeoff_view
r=build_recovery_tradeoff_view(option="RETRY_CANDIDATE",benefit="HIGH",risk="LOW",cost="LOW")
assert r["read_only"] is True
print("P915_TASK_11_TRADEOFF = PASS")