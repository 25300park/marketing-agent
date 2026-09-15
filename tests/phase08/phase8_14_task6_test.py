from src.common.executive_advisory_option_validation import validate_advisory_options
r=validate_advisory_options([{"option_id":"o1","execution_authority":"NONE","confidence":.8}])
assert r["validation_state"]=="VALIDATED" and r["valid_option_count"]==1
print("EI_8146_OPTION_VALIDATION_GATE_PASS = True")