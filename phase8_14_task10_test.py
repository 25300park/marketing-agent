from executive_decision_dependency_check import evaluate_decision_dependencies
r=evaluate_decision_dependencies({"o2":["o1"],"o1":[]})
assert r["dependency_state"]=="VALIDATED"
print("EI_81410_DEPENDENCY_GATE_PASS = True")