from copy import deepcopy
ADOPTION_RECORD_VERSION = "EXECUTIVE_MANUAL_ADOPTION_RECORD/v1"

def build_manual_adoption_record(*, adoption_id, proposal_id, executed_by_role, executed_at, evidence_refs):
    if not adoption_id or not executed_by_role:
        raise ValueError("MANUAL_ADOPTION_RECORD_REQUIRED")
    return {
        "adoption_id":str(adoption_id),
        "proposal_id":str(proposal_id),
        "executed_by_role":str(executed_by_role),
        "executed_at":executed_at,
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "execution_origin":"HUMAN_MANUAL",
    }
