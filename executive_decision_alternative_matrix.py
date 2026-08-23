ALTERNATIVE_MATRIX_VERSION = "EXECUTIVE_DECISION_ALTERNATIVE_MATRIX/v1"

def build_decision_alternative_matrix(options):
    out=[]
    for x in options or []:
        net=float(x.get("net_value") or 0)
        confidence=float(x.get("confidence") or 0)
        risk=float(x.get("risk") or 0)
        decision_score=round(net + confidence - risk, 6)
        out.append({**x,"decision_score":decision_score})
    out.sort(key=lambda x:(-x["decision_score"],str(x.get("option_id",""))))
    for i,x in enumerate(out,1): x["rank"]=i
    return out
