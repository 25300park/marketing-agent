def build_corrective_decision_state(*,decision_state,decision_origin):
    return {"decision_state":str(decision_state or "UNKNOWN").upper(),"decision_origin":str(decision_origin or "UNKNOWN").upper(),"auto_decision":False,"execution_authority":"NONE"}
