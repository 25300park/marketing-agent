OPTION_VALIDATION_VERSION = "EXECUTIVE_ADVISORY_OPTION_VALIDATION/v1"

def validate_advisory_options(options):
    rows = list(options or [])
    if not rows:
        return {"validation_state":"INCOMPLETE","valid_option_count":0}
    valid = 0
    for x in rows:
        no_exec = str(x.get("execution_authority") or "NONE").upper()=="NONE"
        confidence = x.get("confidence")
        if no_exec and confidence is not None and float(confidence) >= 0:
            valid += 1
    state = "VALIDATED" if valid == len(rows) else "DEGRADED" if valid else "BLOCKED"
    return {"validation_state":state,"valid_option_count":valid}
