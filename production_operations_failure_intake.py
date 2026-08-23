from copy import deepcopy
def intake_failure_event(*,component,component_id,failure_code,occurred_at,evidence_refs):
    if not all((component,component_id,failure_code,occurred_at)):
        return {"intake_state":"BLOCKED"}
    return {"intake_state":"ACCEPTED","component":component,"component_id":component_id,"failure_code":failure_code,"occurred_at":occurred_at,"evidence_refs":sorted(set(evidence_refs or [])),"immutable":True}
