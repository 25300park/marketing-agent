from copy import deepcopy
RATIONALE_VERSION = "EXECUTIVE_DECISION_RATIONALE/v1"

def build_decision_rationale(*, decision_id, summary, reason_codes, evidence_refs):
    return {
        "decision_id":str(decision_id),
        "summary":str(summary),
        "reason_codes":sorted(set(str(x).upper() for x in (reason_codes or []))),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
