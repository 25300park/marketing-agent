from executive_expected_actual_comparison import compare_expected_actual
r=compare_expected_actual(expected=3.0,actual=3.2,tolerance=.1)
assert r["comparison_state"]=="ABOVE_EXPECTATION" and round(r["variance"],2)==.2
print("EI_8166_COMPARISON_GATE_PASS = True")