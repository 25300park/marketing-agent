from copy import deepcopy
COMPARISON_VERSION = "EXECUTIVE_SCENARIO_COMPARISON/v1"

def compare_scenarios(options):
    out=[]
    for option in deepcopy(options or []):
        impacts=option.get("impacts") or []
        up=sum(1 for x in impacts if x.get("direction")=="UP")
        down=sum(1 for x in impacts if x.get("direction")=="DOWN")
        score=up-down
        out.append({"option_id":option.get("option_id"),"net_impact_score":score,"risk_level":option.get("risk_level","UNKNOWN"),"confidence":option.get("confidence")})
    out.sort(key=lambda x:(-x["net_impact_score"],str(x["risk_level"]),str(x["option_id"])))
    return out
