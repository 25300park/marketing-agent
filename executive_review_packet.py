from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_REVIEW_PACKET/v1"

def build_review_packet(*, decision_record, outcome_comparisons, followup_state, confidence, evidence_refs):
    return {
        "decision_record":deepcopy(decision_record),
        "outcome_comparisons":deepcopy(outcome_comparisons or []),
        "followup_state":str(followup_state),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
    }
