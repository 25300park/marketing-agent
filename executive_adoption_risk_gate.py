RISK_GATE_VERSION = "EXECUTIVE_ADOPTION_RISK_GATE/v1"

def evaluate_adoption_risk(*, scope_risk, confidence, conflict_count):
    risk=str(scope_risk or "UNKNOWN").upper()
    if risk=="CRITICAL" or int(conflict_count or 0) >= 3:
        return {"risk_gate":"BLOCKED","reason":"RISK_TOO_HIGH"}
    if confidence is None:
        return {"risk_gate":"UNKNOWN","reason":"CONFIDENCE_UNKNOWN"}
    if float(confidence) < .50:
        return {"risk_gate":"DEGRADED","reason":"LOW_CONFIDENCE"}
    return {"risk_gate":"PASS","reason":"RISK_ACCEPTABLE_FOR_MANUAL_REVIEW"}
