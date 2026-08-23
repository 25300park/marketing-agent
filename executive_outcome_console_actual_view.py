def build_actual_outcome_view(*,summary,actual_value,unit,observed_at,source_ref):
    return {"summary":str(summary),"actual_value":actual_value,"unit":str(unit),"observed_at":observed_at,"source_ref":str(source_ref),"read_only":True}
