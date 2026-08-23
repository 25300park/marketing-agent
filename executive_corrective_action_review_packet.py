from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_CORRECTIVE_ACTION_REVIEW_PACKET/v1"

def build_executive_review_packet(*, review_case, variance_review, risk_review, root_causes, corrective_actions, revisit_recommendation, confidence, evidence_refs):
    return {
        "review_case":deepcopy(review_case),
        "variance_review":deepcopy(variance_review or {}),
        "risk_review":deepcopy(risk_review or {}),
        "root_causes":deepcopy(root_causes or []),
        "corrective_actions":deepcopy(corrective_actions or []),
        "revisit_recommendation":str(revisit_recommendation),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "review_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
