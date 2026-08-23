from copy import deepcopy
REVIEW_BINDING_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_REVIEW_BINDING/v1"

def bind_review_packet(*, corrective_decision_id, review_id, review_packet_ref, corrective_action_ids):
    return {
        "corrective_decision_id":str(corrective_decision_id),
        "review_id":str(review_id),
        "review_packet_ref":str(review_packet_ref),
        "corrective_action_ids":sorted(set(str(x) for x in (deepcopy(corrective_action_ids or [])))),
    }
