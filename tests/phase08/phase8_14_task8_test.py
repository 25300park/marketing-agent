from executive_decision_alternative_matrix import build_decision_alternative_matrix
r=build_decision_alternative_matrix([{"option_id":"o1","net_value":.7,"confidence":.8,"risk":.2},{"option_id":"o2","net_value":.5,"confidence":.9,"risk":.1}])
assert r[0]["option_id"]=="o1" and r[0]["rank"]==1
print("EI_8148_ALTERNATIVE_MATRIX_GATE_PASS = True")