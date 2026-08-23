def build_corrective_tradeoff_view(*,candidate_id,benefit,risk,cost,notes):
    return {"candidate_id":str(candidate_id),"benefit":benefit,"risk":risk,"cost":cost,"notes":list(notes or []),"display_only":True,"selection_authority":"NONE","execution_authority":"NONE"}
