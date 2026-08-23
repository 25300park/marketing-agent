TRADEOFF_VERSION = "EXECUTIVE_OPTION_TRADEOFF_MATRIX/v1"

def build_option_tradeoff_matrix(options):
    out=[]
    for item in options or []:
        benefit=float(item.get("expected_benefit") or 0)
        risk=float(item.get("risk") or 0)
        confidence=float(item.get("confidence") or 0)
        out.append({**item,"net_value":round(benefit-risk,6),"confidence":confidence})
    out.sort(key=lambda x:(-x["net_value"],-x["confidence"],str(x.get("option_id",""))))
    return out
