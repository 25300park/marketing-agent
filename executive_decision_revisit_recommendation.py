REVISIT_VERSION = "EXECUTIVE_DECISION_REVISIT_RECOMMENDATION/v1"

def build_decision_revisit_recommendation(*, followup_trigger, material_negative_count, risk_materialized_count):
    trigger=str(followup_trigger or "UNKNOWN").upper()
    negatives=int(material_negative_count or 0)
    risks=int(risk_materialized_count or 0)
    if trigger=="ESCALATION_REQUIRED" or negatives>=2 or risks>=2:
        return "REVISIT_STRONGLY_RECOMMENDED"
    if trigger=="REVIEW_REQUIRED" or negatives>0 or risks>0:
        return "REVISIT_RECOMMENDED"
    if trigger=="NONE":
        return "NO_REVISIT"
    return "UNKNOWN"
