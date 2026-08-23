from copy import deepcopy
LEARNING_RECORD_VERSION = "EXECUTIVE_LEARNING_RECORD/v1"

def build_learning_record(*, learning_id, decision_id, outcome_state, variance_level, evidence_refs):
    if not learning_id:
        raise ValueError("LEARNING_ID_REQUIRED")
    return {
        "learning_id": str(learning_id),
        "decision_id": str(decision_id),
        "outcome_state": str(outcome_state or "UNKNOWN").upper(),
        "variance_level": str(variance_level or "UNKNOWN").upper(),
        "evidence_refs": sorted(set(deepcopy(evidence_refs or []))),
    }
