from executive_policy_impact_assessment import assess_policy_impact
r=assess_policy_impact(affected_processes=["review","review"],risk_reduction_score=.8,complexity_score=.3)
assert r["net_policy_value"]==.5 and r["recommendation"]=="REVIEW"
print("EI_8712_POLICY_IMPACT_GATE_PASS = True")