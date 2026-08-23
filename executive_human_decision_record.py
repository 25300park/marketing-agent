from copy import deepcopy
DECISION_RECORD_VERSION = "EXECUTIVE_HUMAN_DECISION_RECORD/v1"

def build_human_decision_record(*, decision_id, validation_id, selected_option_id, decision_state, decided_by_role, decided_at, evidence_refs):
    if not decision_id or not validation_id or not decided_by_role:
        raise ValueError("HUMAN_DECISION_RECORD_REQUIRED")
    return {
        "decision_id":str(decision_id),
        "validation_id":str(validation_id),
        "selected_option_id":None if selected_option_id is None else str(selected_option_id),
        "decision_state":str(decision_state or "UNKNOWN").upper(),
        "decided_by_role":str(decided_by_role),
        "decided_at":decided_at,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_origin":"HUMAN_MANUAL",
        "execution_authority":"NONE",
    }
