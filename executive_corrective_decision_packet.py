from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_HUMAN_CORRECTIVE_DECISION_PACKET/v1"

def build_human_corrective_decision_packet(*, case, ranked_actions, risk_benefit, recommendation, confidence, evidence_refs):
    return {
        "case":deepcopy(case),
        "ranked_actions":deepcopy(ranked_actions or []),
        "risk_benefit":deepcopy(risk_benefit or []),
        "recommendation":str(recommendation),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "approval_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
