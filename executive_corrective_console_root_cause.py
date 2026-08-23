from copy import deepcopy
def build_root_cause_view(*,cause_state,confidence,evidence_refs):
    return {"cause_state":str(cause_state).upper(),"confidence":float(confidence or 0),"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"read_only":True}
