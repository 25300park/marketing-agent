def build_recovery_tradeoff_view(*,option,benefit,risk,cost):
    return {"option":str(option).upper(),"benefit":benefit,"risk":risk,"cost":cost,"read_only":True}
