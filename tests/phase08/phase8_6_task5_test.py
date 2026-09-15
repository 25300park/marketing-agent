from executive_outcome_comparison import compare_outcome
assert compare_outcome(baseline=2,target=3,actual=3.2,direction="UP")["outcome_state"]=="ON_TRACK"
assert compare_outcome(baseline=2,target=3,actual=2.5,direction="UP")["outcome_state"]=="OFF_TRACK"
print("EI_865_COMPARISON_GATE_PASS = True")