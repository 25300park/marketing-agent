from executive_recommendation_effectiveness import evaluate_recommendation_effectiveness
r=evaluate_recommendation_effectiveness(recommendation_priority="HIGH",decision_effectiveness="EFFECTIVE")
assert r["learning_weight"]==.9
print("EI_875_RECOMMENDATION_EFFECTIVENESS_GATE_PASS = True")