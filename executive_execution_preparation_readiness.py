def build_preparation_readiness(*,state,reason):
    return {"state":str(state or "UNKNOWN").upper(),"reason":str(reason),"execution_authorized":False,"execution_authority":"NONE"}
