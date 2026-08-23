from copy import deepcopy
def build_company_health_card(*,health,confidence,freshness,evidence_refs):
    return {
        "health":str(health).upper(),
        "confidence":float(confidence or 0),
        "freshness":str(freshness).upper(),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "read_only":True,
    }
