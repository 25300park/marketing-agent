from executive_advisory_conflict_check import check_advisory_conflicts
assert check_advisory_conflicts([{"conflict_state":"NONE"}])["validation_state"]=="VALIDATED"
assert check_advisory_conflicts([{"conflict_state":"CONFLICT"}])["validation_state"]=="BLOCKED"
print("EI_8145_CONFLICT_GATE_PASS = True")