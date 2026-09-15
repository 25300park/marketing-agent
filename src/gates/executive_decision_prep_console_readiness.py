def build_decision_readiness_view(*,readiness,source_state):
    return {"readiness":str(readiness or "UNKNOWN").upper(),"source_state":str(source_state),"reclassified":False,"read_only":True}
