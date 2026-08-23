from executive_corrective_decision_alternatives import compare_corrective_alternatives
r=compare_corrective_alternatives([{"action_id":"ca1","benefit":.8,"risk":.2,"confidence":.9},{"action_id":"ca2","benefit":.5,"risk":.1,"confidence":.8}])
assert r[0]["action_id"]=="ca1" and r[0]["rank"]==1
print("EI_8187_ALTERNATIVE_GATE_PASS = True")