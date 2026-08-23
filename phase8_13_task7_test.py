from executive_failure_pattern_synthesis import synthesize_failure_patterns
r=synthesize_failure_patterns([{"pattern":"X","effectiveness":"INEFFECTIVE"},{"pattern":"X","effectiveness":"INEFFECTIVE"}])
assert r[0]["pattern"]=="X" and r[0]["count"]==2
print("EI_8137_FAILURE_SYNTHESIS_GATE_PASS = True")