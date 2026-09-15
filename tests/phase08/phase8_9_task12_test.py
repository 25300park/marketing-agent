from src.common.executive_post_adoption_validation import evaluate_post_adoption_validation
assert evaluate_post_adoption_validation(checks_passed=3,checks_total=3)["validation_state"]=="PASS"
assert evaluate_post_adoption_validation(checks_passed=1,checks_total=3)["validation_state"]=="READY"
print("EI_8912_POST_VALIDATION_GATE_PASS = True")