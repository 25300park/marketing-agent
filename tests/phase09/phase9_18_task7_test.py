from executive_recovery_closure_side_effects import assess_side_effect_closure
r=assess_side_effect_closure(expected_refs=["campaign:c1"],observed_refs=["campaign:c1"])
assert r["side_effect_state"]=="ACCEPTABLE"
print("P918_TASK_07_SIDE_EFFECTS = PASS")