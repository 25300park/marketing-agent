PRIORITY_VERSION = "EXECUTIVE_RECOMMENDATION_PRIORITY/v1"
def prioritize_recommendation(*, risk_severity, opportunity_detected, confidence):
    sev=str(risk_severity or "LOW").upper()
    if sev=="CRITICAL": return "CRITICAL"
    if sev=="HIGH": return "HIGH"
    if opportunity_detected and confidence>=0.80: return "HIGH"
    if confidence>=0.60: return "MEDIUM"
    return "LOW"
