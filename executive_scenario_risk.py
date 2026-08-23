RISK_VERSION = "EXECUTIVE_SCENARIO_RISK/v1"

def project_risk(*, lineage_status, freshness, assumption_confidence, projected_impacts):
    if lineage_status != "VALID":
        return {"risk_level":"CRITICAL","reason":"LINEAGE_NOT_VALID"}
    if freshness in ("UNKNOWN","EXPIRED"):
        return {"risk_level":"HIGH","reason":"FRESHNESS_RISK"}
    if assumption_confidence is None:
        return {"risk_level":"UNKNOWN","reason":"CONFIDENCE_UNKNOWN"}
    negative = sum(1 for x in projected_impacts or [] if x.get("direction") == "DOWN")
    if assumption_confidence < 0.50 or negative >= 2:
        return {"risk_level":"HIGH","reason":"HIGH_SCENARIO_RISK"}
    if assumption_confidence < 0.75 or negative == 1:
        return {"risk_level":"MEDIUM","reason":"MODERATE_SCENARIO_RISK"}
    return {"risk_level":"LOW","reason":"LOW_SCENARIO_RISK"}
