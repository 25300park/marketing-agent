POLICY_IMPACT_VERSION = "EXECUTIVE_POLICY_IMPACT_ASSESSMENT/v1"

def assess_policy_impact(*, affected_processes, risk_reduction_score, complexity_score):
    processes=sorted(set(str(x) for x in (affected_processes or [])))
    rr=max(0.0,min(1.0,float(risk_reduction_score or 0)))
    cx=max(0.0,min(1.0,float(complexity_score or 0)))
    net=round(rr-cx,6)
    return {"affected_processes":processes,"net_policy_value":net,"recommendation":"REVIEW" if net>=0 else "DEFER"}
