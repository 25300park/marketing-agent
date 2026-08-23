from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_ADVISORY_PACKET/v1"

def build_executive_advisory_packet(*, request, options, tradeoffs, lessons, confidence, evidence_refs):
    return {
        "request":deepcopy(request),
        "options":deepcopy(options or []),
        "tradeoffs":deepcopy(tradeoffs or []),
        "lessons":deepcopy(lessons or []),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
