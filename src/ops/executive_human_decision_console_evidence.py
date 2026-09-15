from copy import deepcopy
def bind_human_decision_evidence(*,evidence_refs,evidence_state):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"evidence_state":str(evidence_state or "UNKNOWN").upper(),"required":True}
