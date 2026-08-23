def build_outcome_variance_view(*,variance_value,variance_unit,variance_state):
    return {"variance_value":variance_value,"variance_unit":str(variance_unit),"variance_state":str(variance_state).upper(),"mutated":False,"read_only":True}
