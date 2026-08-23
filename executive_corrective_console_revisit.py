def build_decision_revisit_recommendation_view(*,recommendation,reason,source_state):
    return {"recommendation":str(recommendation).upper(),"reason":str(reason),"source_state":str(source_state),"decision_mutation":False,"execution_authority":"NONE","read_only":True}
