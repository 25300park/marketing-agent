def build_decision_confidence_view(*,confidence,confidence_state):
    return {"confidence":float(confidence or 0),"confidence_state":str(confidence_state or "UNKNOWN").upper(),"mutated":False,"read_only":True}
