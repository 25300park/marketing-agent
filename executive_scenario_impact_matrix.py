from copy import deepcopy
MATRIX_VERSION = "EXECUTIVE_SCENARIO_IMPACT_MATRIX/v1"

def build_impact_matrix(options):
    rows = []
    for option in deepcopy(options or []):
        oid = option.get("option_id")
        for impact in option.get("impacts") or []:
            rows.append({
                "option_id": oid,
                "kpi_id": impact.get("kpi_id"),
                "baseline": impact.get("baseline"),
                "projected": impact.get("projected"),
                "direction": impact.get("direction"),
            })
    rows.sort(key=lambda x:(str(x["kpi_id"]),str(x["option_id"])))
    return rows
