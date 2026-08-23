from copy import deepcopy
def build_decision_evidence_summary(*,evidence_refs,evidence_state,source_count):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"evidence_state":str(evidence_state or "UNKNOWN").upper(),"source_count":int(source_count or 0),"read_only":True}
