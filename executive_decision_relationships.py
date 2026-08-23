RELATIONSHIP_VERSION = "EXECUTIVE_DECISION_RELATIONSHIPS/v1"
def evaluate_relationship(*, primary_name, primary_delta, secondary_name, secondary_delta):
    if primary_delta is None or secondary_delta is None: r="UNKNOWN"
    elif (primary_delta>0 and secondary_delta<0) or (primary_delta<0 and secondary_delta>0): r="DIVERGENT"
    elif primary_delta==0 and secondary_delta==0: r="FLAT"
    else: r="ALIGNED"
    return {"primary":primary_name,"secondary":secondary_name,"relationship":r}
