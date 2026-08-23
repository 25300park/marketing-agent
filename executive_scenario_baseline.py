from copy import deepcopy
BASELINE_VERSION = "EXECUTIVE_SCENARIO_BASELINE/v1"

def build_baseline(*, scenario_id, kpis, evidence_refs):
    items = sorted(deepcopy(kpis or []), key=lambda x: str(x.get("kpi_id","")))
    return {
        "scenario_id": str(scenario_id),
        "scenario_type": "BASELINE",
        "kpis": items,
        "evidence_refs": sorted(set(deepcopy(evidence_refs or []))),
    }
