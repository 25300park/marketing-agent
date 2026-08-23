from copy import deepcopy
def build_execution_impact_preview(*,impact_level,blast_radius,affected_refs):
    return {"impact_level":str(impact_level).upper(),"blast_radius":str(blast_radius).upper(),"affected_refs":sorted(set(deepcopy(affected_refs or []))),"preview_only":True,"execution_authority":"NONE"}
