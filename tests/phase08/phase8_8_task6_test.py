from src.common.executive_policy_control_validation import validate_change_controls
assert validate_change_controls(["HUMAN_APPROVAL_REQUIRED","ROLLBACK_DEFINED","AUDIT_REQUIRED","READ_ONLY_PREVIEW"])["validation_state"]=="VALID"
assert validate_change_controls(["HUMAN_APPROVAL_REQUIRED"])["validation_state"]=="BLOCKED"
print("EI_886_CONTROL_GATE_PASS = True")