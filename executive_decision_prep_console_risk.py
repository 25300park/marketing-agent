def build_decision_risk_view(*,risk_state,risk_score,risk_factors):
    return {"risk_state":str(risk_state or "UNKNOWN").upper(),"risk_score":float(risk_score or 0),"risk_factors":sorted(set(str(x) for x in (risk_factors or []))),"recalculated":False,"read_only":True}
