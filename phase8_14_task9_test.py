from executive_decision_risk_summary import build_decision_risk_summary
r=build_decision_risk_summary([{"risk_level":"HIGH"},{"risk_level":"LOW"}])
assert r["highest_risk"]=="HIGH" and r["risk_count"]==2
print("EI_8149_RISK_SUMMARY_GATE_PASS = True")