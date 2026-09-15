from executive_decision_effectiveness_evaluation import evaluate_decision_effectiveness
assert evaluate_decision_effectiveness(positive_count=2,negative_count=0,unknown_count=0)=="EFFECTIVE"
assert evaluate_decision_effectiveness(positive_count=0,negative_count=2,unknown_count=0)=="INEFFECTIVE"
print("EI_8168_EFFECTIVENESS_GATE_PASS = True")