from copy import deepcopy
def bind_recovery_authorization_evidence(*,evidence_refs):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"required":True,"recovery_executed":False}
