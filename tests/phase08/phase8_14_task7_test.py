from src.common.executive_advisory_tradeoff_validation import validate_tradeoffs
r=validate_tradeoffs([{"option_id":"o1","net_value":.6,"confidence":.8}])
assert r["validation_state"]=="VALIDATED"
print("EI_8147_TRADEOFF_VALIDATION_GATE_PASS = True")