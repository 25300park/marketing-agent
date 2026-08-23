from executive_success_pattern_synthesis import synthesize_success_patterns
r=synthesize_success_patterns([{"pattern":"A","effectiveness":"EFFECTIVE"},{"pattern":"A","effectiveness":"EFFECTIVE"},{"pattern":"B","effectiveness":"PARTIAL"}])
assert r[0]["pattern"]=="A" and r[0]["count"]==2
print("EI_8136_SUCCESS_SYNTHESIS_GATE_PASS = True")