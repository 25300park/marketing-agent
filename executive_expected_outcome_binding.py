from copy import deepcopy
EXPECTED_OUTCOME_VERSION = "EXECUTIVE_EXPECTED_OUTCOME_BINDING/v1"

def bind_expected_outcomes(*, decision_id, outcomes):
    rows=[]
    for item in deepcopy(outcomes or []):
        rows.append({
            "metric":str(item.get("metric") or ""),
            "target":item.get("target"),
            "direction":str(item.get("direction") or "TARGET").upper(),
        })
    rows.sort(key=lambda x:(x["metric"],str(x["target"])))
    return {"decision_id":str(decision_id),"expected_outcomes":rows}
