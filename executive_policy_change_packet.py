from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_POLICY_CHANGE_PACKET/v1"

def build_policy_change_packet(*, proposal, validation, impact, conflicts, adoption_plan, rollback_plan, confidence, evidence_refs):
    return {
        "proposal":deepcopy(proposal),
        "validation":deepcopy(validation),
        "impact":deepcopy(impact),
        "conflicts":deepcopy(conflicts),
        "adoption_plan":deepcopy(adoption_plan),
        "rollback_plan":deepcopy(rollback_plan),
        "confidence":confidence,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
        "execution_mode":"MANUAL_ONLY",
    }
