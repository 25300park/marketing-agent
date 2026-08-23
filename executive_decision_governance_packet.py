from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_DECISION_GOVERNANCE_PACKET/v1"

def build_decision_governance_packet(*, decision_record, rationale, rejections, accountability, trace, evidence_refs):
    return {
        "decision_record":deepcopy(decision_record),
        "rationale":deepcopy(rationale),
        "rejections":deepcopy(rejections or []),
        "accountability":deepcopy(accountability),
        "trace":deepcopy(trace),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
