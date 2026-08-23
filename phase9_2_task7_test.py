from executive_dashboard_financial_efficiency import build_financial_efficiency_summary
r=build_financial_efficiency_summary(roas=3.1,roi=.42,cac=1200,cpl=180,confidence=.9)
assert r["roas"]==3.1 and r["confidence"]==.9
print("P92_TASK_07_FINANCIAL_EFFICIENCY = PASS")