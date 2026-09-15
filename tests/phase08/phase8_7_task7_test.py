from executive_portfolio_decision_quality import evaluate_portfolio_quality
r=evaluate_portfolio_quality(decisions=[{"effectiveness":"EFFECTIVE"},{"effectiveness":"PARTIAL"}])
assert r["quality_score"]==.75
print("EI_877_PORTFOLIO_QUALITY_GATE_PASS = True")