def build_corrective_readiness_view(*,readiness,source_state):
    return {"readiness":str(readiness).upper(),"source_state":str(source_state),"reclassified":False,"read_only":True}
