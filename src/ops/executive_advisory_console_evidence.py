from copy import deepcopy
def build_advisory_evidence_view(*,evidence_refs,freshness,source_count):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"freshness":str(freshness or "UNKNOWN").upper(),"source_count":int(source_count or 0),"read_only":True}
