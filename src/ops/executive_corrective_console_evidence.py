from copy import deepcopy
def build_corrective_evidence_view(*,evidence_refs,evidence_state,source_count):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"evidence_state":str(evidence_state).upper(),"source_count":int(source_count or 0),"required":True,"read_only":True}
