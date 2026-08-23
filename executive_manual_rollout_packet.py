from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_MANUAL_ROLLOUT_PACKET/v1"

def build_manual_rollout_packet(*, candidate, precheck, window, owner, rollback_readiness, validation_plan, evidence_refs):
    return {
        "candidate":deepcopy(candidate),
        "precheck":deepcopy(precheck),
        "window":deepcopy(window),
        "owner":deepcopy(owner),
        "rollback_readiness":rollback_readiness,
        "validation_plan":deepcopy(validation_plan),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "decision_authority":"HUMAN_ONLY",
        "execution_mode":"MANUAL_ONLY",
    }
