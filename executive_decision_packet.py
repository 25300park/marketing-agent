from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_DECISION_PACKET/v1"

def build_decision_packet(*, portfolio_id, ranked_items, summary, evidence_refs):
    return {
        "portfolio_id":str(portfolio_id),
        "ranked_items":deepcopy(ranked_items or []),
        "summary":deepcopy(summary or {}),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
    }
