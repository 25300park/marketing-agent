from copy import deepcopy
EXPECTED_OUTCOME_VERSION = "EXECUTIVE_EXPECTED_OUTCOME/v1"

def normalize_expected_outcomes(outcomes):
    rows=[]
    for kpi_id, spec in sorted((outcomes or {}).items()):
        data=deepcopy(spec or {})
        rows.append({
            "kpi_id": str(kpi_id),
            "baseline": data.get("baseline"),
            "target": data.get("target"),
            "direction": str(data.get("direction") or "UNKNOWN").upper(),
            "review_period": str(data.get("review_period") or ""),
        })
    return rows
