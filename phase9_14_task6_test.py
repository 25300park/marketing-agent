from executive_execution_verification_side_effects import verify_side_effects
r=verify_side_effects(expected_refs=["campaign:c1"],observed_refs=["campaign:c1"])
assert r["side_effect_state"]=="VERIFIED"
print("P914_TASK_06_SIDE_EFFECTS = PASS")