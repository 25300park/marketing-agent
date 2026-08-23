CONTRADICTION_VERSION = "EXECUTIVE_CONTRADICTION_RESOLUTION/v1"

def evaluate_contradiction(cases):
    directions={str(x.get("direction") or "UNKNOWN").upper() for x in (cases or [])}
    directions.discard("UNKNOWN")
    if not directions:
        return {"synthesis_state":"INSUFFICIENT","directions":[]}
    if len(directions)>1:
        return {"synthesis_state":"CONFLICTED","directions":sorted(directions)}
    return {"synthesis_state":"SUPPORTED","directions":sorted(directions)}
