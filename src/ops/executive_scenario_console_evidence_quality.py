from copy import deepcopy
def build_evidence_quality_view(*,quality_state,confidence,evidence_refs):
    return {"quality_state":str(quality_state or "UNKNOWN").upper(),"confidence":float(confidence or 0),"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"read_only":True}
