from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_HUMAN_DECISION_PACKET/v1"

def build_human_decision_packet(*, validation_request, alternatives, risk_summary, dependencies, confidence, evidence_refs):
    return {
        "validation_request":deepcopy(validation_request),
        "alternatives":deepcopy(alternatives or []),
        "risk_summary":deepcopy(risk_summary or {}),
        "dependencies":deepcopy(dependencies or {}),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
