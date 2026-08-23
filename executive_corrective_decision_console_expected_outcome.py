def bind_corrective_expected_outcome(*,summary,target_value,unit,confidence):
    return {"summary":str(summary),"target_value":target_value,"unit":str(unit),"confidence":float(confidence or 0),"read_only":True}
