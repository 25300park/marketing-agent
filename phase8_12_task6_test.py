from executive_case_applicability import evaluate_case_applicability
assert evaluate_case_applicability(requested_scope="campaign",case_scope="campaign",confidence=.8)=="APPLICABLE"
assert evaluate_case_applicability(requested_scope="campaign",case_scope="provider",confidence=.8)=="NOT_APPLICABLE"
print("EI_8126_APPLICABILITY_GATE_PASS = True")