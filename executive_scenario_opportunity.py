OPPORTUNITY_VERSION = "EXECUTIVE_SCENARIO_OPPORTUNITY/v1"

def project_opportunity(*, projected_impacts, freshness, lineage_status):
    if freshness != "FRESH" or lineage_status != "VALID":
        return {"detected":False,"score":0,"reason":"EVIDENCE_NOT_ELIGIBLE"}
    up = sum(1 for x in projected_impacts or [] if x.get("direction") == "UP")
    down = sum(1 for x in projected_impacts or [] if x.get("direction") == "DOWN")
    score = max(0, up * 2 - down)
    return {"detected":score > 0,"score":score,"reason":"POSITIVE_PROJECTED_IMPACT" if score > 0 else "NO_OPPORTUNITY"}
