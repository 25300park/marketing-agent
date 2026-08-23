def build_material_variance_view(*,variance_value,variance_unit,materiality,source_ref):
    return {"variance_value":variance_value,"variance_unit":str(variance_unit),"materiality":str(materiality).upper(),"source_ref":str(source_ref),"mutated":False,"read_only":True}
