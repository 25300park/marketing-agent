from executive_corrective_decision_risk_benefit import reassess_risk_benefit
r=reassess_risk_benefit(action_id="ca1",benefit=.8,risk=.2,uncertainty=.1)
assert r["net_assessment"]==.5
print("EI_8188_RISK_BENEFIT_GATE_PASS = True")