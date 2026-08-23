from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_FOLLOWUP_PACKET/v1"

def build_executive_followup_packet(*, followup_case, comparisons, risk_summary, effectiveness, followup_trigger, confidence, evidence_refs):
    return {
        "followup_case":deepcopy(followup_case),
        "comparisons":deepcopy(comparisons or []),
        "risk_summary":deepcopy(risk_summary or {}),
        "effectiveness":str(effectiveness),
        "followup_trigger":str(followup_trigger),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "review_authority":"HUMAN_ONLY",
        "execution_authority":"NONE",
    }
