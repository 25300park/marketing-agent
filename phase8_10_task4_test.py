from executive_adoption_result_comparison import compare_adoption_result
assert compare_adoption_result(expected=3,actual=3)["outcome_state"]=="VERIFIED"
assert compare_adoption_result(expected=3,actual=2)["outcome_state"]=="PARTIAL"
print("EI_8104_RESULT_COMPARISON_GATE_PASS = True")