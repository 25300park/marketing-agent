from executive_corrective_action_tradeoff import build_corrective_action_tradeoff_matrix
r=build_corrective_action_tradeoff_matrix([{"action_id":"a1","benefit":.8,"risk":.2,"confidence":.9}])
assert r[0]["net_value"]==.6 and r[0]["rank"]==1
print("EI_8179_TRADEOFF_GATE_PASS = True")