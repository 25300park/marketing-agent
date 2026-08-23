from executive_portfolio_constraints import evaluate_constraints
assert evaluate_constraints(required_capacity=10,available_capacity=8)["status"]=="CONSTRAINED"
assert evaluate_constraints(required_capacity=8,available_capacity=10)["status"]=="SATISFIED"
print("EI_856_CONSTRAINT_GATE_PASS = True")