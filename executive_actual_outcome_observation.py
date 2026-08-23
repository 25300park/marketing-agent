from copy import deepcopy
ACTUAL_OUTCOME_VERSION = "EXECUTIVE_ACTUAL_OUTCOME_OBSERVATION/v1"

def build_actual_outcome_observation(*, observation_id, decision_id, metric, value, observed_at, evidence_refs):
    if not observation_id or not decision_id or not metric:
        raise ValueError("OUTCOME_OBSERVATION_REQUIRED")
    return {
        "observation_id":str(observation_id),
        "decision_id":str(decision_id),
        "metric":str(metric),
        "value":value,
        "observed_at":observed_at,
        "outcome_state":"OBSERVED",
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
    }
