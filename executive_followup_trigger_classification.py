TRIGGER_VERSION = "EXECUTIVE_FOLLOWUP_TRIGGER_CLASSIFICATION/v1"

def classify_followup_trigger(*, effectiveness, risk_state, material_negative_count):
    eff=str(effectiveness or "UNKNOWN").upper()
    risk=str(risk_state or "UNKNOWN").upper()
    negatives=int(material_negative_count or 0)
    if risk=="MATERIALIZED" or negatives>=2:
        return "ESCALATION_REQUIRED"
    if eff=="INEFFECTIVE" or negatives==1:
        return "REVIEW_REQUIRED"
    if eff=="EFFECTIVE" and risk=="NONE":
        return "NONE"
    return "UNKNOWN"
