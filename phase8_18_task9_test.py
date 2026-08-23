from executive_corrective_decision_priority import prioritize_corrective_actions
r=prioritize_corrective_actions([{"action_id":"ca1","net_assessment":.5,"confidence":.9},{"action_id":"ca2","net_assessment":.3,"confidence":.95}])
assert r[0]["action_id"]=="ca1" and r[0]["priority_rank"]==1
print("EI_8189_PRIORITY_GATE_PASS = True")