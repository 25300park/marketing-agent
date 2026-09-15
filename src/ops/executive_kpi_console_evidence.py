from copy import deepcopy
def build_kpi_evidence_view(*,evidence_refs,source_count):
    return {"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"source_count":int(source_count or 0),"read_only":True}
