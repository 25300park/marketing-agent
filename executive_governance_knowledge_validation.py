KNOWLEDGE_VALIDATION_VERSION = "EXECUTIVE_GOVERNANCE_KNOWLEDGE_VALIDATION/v1"

def validate_knowledge_entry(*, evidence_count, repeated_occurrences, confidence):
    if evidence_count is None or repeated_occurrences is None or confidence is None:
        return "UNKNOWN"
    if int(evidence_count) <= 0:
        return "BLOCKED"
    if int(repeated_occurrences) < 1:
        return "INCOMPLETE"
    if float(confidence) < .50:
        return "DEGRADED"
    return "VALIDATED"
