from copy import deepcopy
OBSERVATION_VERSION = "EXECUTIVE_OUTCOME_OBSERVATION/v1"

def bind_observation(*, decision_id, kpi_id, value, observed_at, source_refs, lineage_status, freshness):
    return {
        "decision_id": str(decision_id),
        "kpi_id": str(kpi_id),
        "value": value,
        "observed_at": observed_at,
        "source_refs": sorted(set(deepcopy(source_refs or []))),
        "lineage_status": str(lineage_status or "UNKNOWN").upper(),
        "freshness": str(freshness or "UNKNOWN").upper(),
    }
