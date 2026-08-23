from executive_policy_scope_impact import assess_scope_impact
r=assess_scope_impact(affected_components=["b","a","a"],dependency_count=6,criticality="MEDIUM")
assert r["affected_components"]==["a","b"] and r["scope_risk"]=="HIGH"
print("EI_884_SCOPE_IMPACT_GATE_PASS = True")