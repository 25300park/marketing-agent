RISK_BENEFIT_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_RISK_BENEFIT/v1"

def reassess_risk_benefit(*, action_id, benefit, risk, uncertainty):
    b=float(benefit or 0); r=float(risk or 0); u=float(uncertainty or 0)
    return {"action_id":str(action_id),"benefit":b,"risk":r,"uncertainty":u,"net_assessment":round(b-r-u,6)}
