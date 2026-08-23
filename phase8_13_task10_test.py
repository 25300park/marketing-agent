from executive_option_tradeoff_matrix import build_option_tradeoff_matrix
r=build_option_tradeoff_matrix([{"option_id":"o1","expected_benefit":.8,"risk":.2,"confidence":.9}])
assert r[0]["net_value"]==.6 and r[0]["option_id"]=="o1"
print("EI_81310_TRADEOFF_GATE_PASS = True")