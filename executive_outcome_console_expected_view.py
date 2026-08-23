def build_expected_outcome_view(*,summary,target_value,unit,source_ref):
    return {"summary":str(summary),"target_value":target_value,"unit":str(unit),"source_ref":str(source_ref),"immutable":True,"read_only":True}
