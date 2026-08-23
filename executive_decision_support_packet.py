from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_DECISION_SUPPORT_PACKET/v1"

def build_decision_support_packet(*, query, ranked_cases, applicability_summary, confidence, evidence_refs):
    return {
        "query":deepcopy(query),
        "ranked_cases":deepcopy(ranked_cases or []),
        "applicability_summary":deepcopy(applicability_summary or {}),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
