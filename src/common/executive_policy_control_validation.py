CONTROL_VALIDATION_VERSION = "EXECUTIVE_POLICY_CONTROL_VALIDATION/v1"

REQUIRED_CONTROLS = ("HUMAN_APPROVAL_REQUIRED","ROLLBACK_DEFINED","AUDIT_REQUIRED","READ_ONLY_PREVIEW")

def validate_change_controls(controls):
    normalized={str(x).upper() for x in (controls or [])}
    missing=[x for x in REQUIRED_CONTROLS if x not in normalized]
    return {"validation_state":"VALID" if not missing else "BLOCKED","missing_controls":missing}
