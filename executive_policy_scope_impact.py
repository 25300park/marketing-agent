from copy import deepcopy
SCOPE_IMPACT_VERSION = "EXECUTIVE_POLICY_SCOPE_IMPACT/v1"

def assess_scope_impact(*, affected_components, dependency_count, criticality):
    components = sorted(set(deepcopy(affected_components or [])))
    dep = int(dependency_count or 0)
    crit = str(criticality or "UNKNOWN").upper()
    if crit == "CRITICAL" or dep >= 10:
        risk = "CRITICAL"
    elif crit == "HIGH" or dep >= 5:
        risk = "HIGH"
    elif crit == "MEDIUM" or dep >= 2:
        risk = "MEDIUM"
    elif crit == "LOW":
        risk = "LOW"
    else:
        risk = "UNKNOWN"
    return {"affected_components":components,"scope_risk":risk,"dependency_count":dep}
