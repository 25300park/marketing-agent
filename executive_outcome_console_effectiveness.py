def build_decision_effectiveness_view(*,effectiveness,score,source_state):
    return {"effectiveness":str(effectiveness).upper(),"score":float(score or 0),"source_state":str(source_state),"reclassified":False,"read_only":True}
