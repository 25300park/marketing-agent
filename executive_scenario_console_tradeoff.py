def build_tradeoff_view(*,option_id,benefit,risk,cost,notes):
    return {"option_id":str(option_id),"benefit":benefit,"risk":risk,"cost":cost,"notes":list(notes or []),"display_only":True,"selection_authority":"NONE","execution_authority":"NONE"}
