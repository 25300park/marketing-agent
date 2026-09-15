from copy import deepcopy
EVIDENCE_BINDING_VERSION = "EXECUTIVE_DECISION_EVIDENCE_BINDING/v1"

def bind_decision_evidence(*, decision_id, packet_refs, evidence_refs):
    return {
        "decision_id":str(decision_id),
        "packet_refs":sorted(set(deepcopy(packet_refs or []))),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
