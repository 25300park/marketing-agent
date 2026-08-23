from copy import deepcopy
REJECTION_RECORD_VERSION = "EXECUTIVE_DECISION_REJECTION_RECORD/v1"

def build_rejection_record(*, decision_id, rejected_option_id, reason, evidence_refs):
    return {
        "decision_id":str(decision_id),
        "rejected_option_id":str(rejected_option_id),
        "reason":str(reason),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
