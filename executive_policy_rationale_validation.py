RATIONALE_VERSION = "EXECUTIVE_POLICY_RATIONALE_VALIDATION/v1"

def validate_rationale(*, evidence_count, repeated_pattern_count, confidence):
    if evidence_count is None or repeated_pattern_count is None or confidence is None:
        return {"validation_state":"UNKNOWN","reason":"MISSING_INPUT"}
    if evidence_count <= 0:
        return {"validation_state":"BLOCKED","reason":"EVIDENCE_REQUIRED"}
    if repeated_pattern_count < 2:
        return {"validation_state":"DEGRADED","reason":"INSUFFICIENT_REPETITION"}
    if confidence < .50:
        return {"validation_state":"DEGRADED","reason":"LOW_CONFIDENCE"}
    return {"validation_state":"VALID","reason":"RATIONALE_SUPPORTED"}
