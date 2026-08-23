from copy import deepcopy
def bind_execution_authorization_evidence(*,evidence_refs,evidence_state):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"evidence_state":str(evidence_state).upper(),"required":True,"execution_performed":False}
