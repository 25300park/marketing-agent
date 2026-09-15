from executive_portfolio_governance import evaluate_governance
assert evaluate_governance(requested_action="REVIEW_ONLY")["governance_status"]=="VALID"
assert evaluate_governance(requested_action="CHANGE_BUDGET")["governance_status"]=="BLOCKED"
print("EI_858_GOVERNANCE_GATE_PASS = True")